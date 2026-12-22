# Create your tests here.
import csv
import io

from datetime import date
from decimal import Decimal

from django.test import TestCase, Client, SimpleTestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse

from .models import Category, Transaction, Budget
from .forms import ExpenseForm, BudgetForm
from .utils import (
    calculate_summary,
    calculate_budget_summary,
    get_monthly_transactions,
    shift_month,
    csv_safe_text
)


User = get_user_model()


class ExpenseTrackTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username='ramesh_test',
            password='TestOnly!9384'
        )

        cls.other_user = User.objects.create_user(
            username='other_test',
            password='TestOnly!9385'
        )

        cls.food = Category.objects.create(
            user=cls.user,
            name='Food',
            type='expense'
        )

        cls.salary = Category.objects.create(
            user=cls.user,
            name='Salary',
            type='income'
        )

        cls.other_category = Category.objects.create(
            user=cls.other_user,
            name='Private Category',
            type='expense'
        )

        cls.month = date(2026, 12, 1)

        cls.income = Transaction.objects.create(
            user=cls.user,
            category=cls.salary,
            title='Monthly Salary',
            amount=Decimal('30000.00'),
            date=cls.month
        )

        cls.expense = Transaction.objects.create(
            user=cls.user,
            category=cls.food,
            title='Groceries',
            amount=Decimal('800.00'),
            date=cls.month
        )

        cls.other_expense = Transaction.objects.create(
            user=cls.other_user,
            category=cls.other_category,
            title='Private Expense',
            amount=Decimal('999.00'),
            date=cls.month
        )

        cls.budget = Budget.objects.create(
            user=cls.user,
            category=cls.food,
            month=cls.month,
            amount=Decimal('1000.00')
        )

        cls.other_budget = Budget.objects.create(
            user=cls.other_user,
            category=cls.other_category,
            month=cls.month,
            amount=Decimal('2000.00')
        )

    def test_positive_transaction_amount(self):

        self.assertGreater(
            self.expense.amount,
            Decimal('0.00')
        )

    def test_negative_amount_validation(self):

        self.expense.amount = Decimal('-100.00')

        with self.assertRaises(ValidationError):

            self.expense.full_clean()

    def test_category_ownership_validation(self):

        self.expense.category = self.other_category

        with self.assertRaises(ValidationError):

            self.expense.full_clean()

    def test_financial_summary(self):

        transactions = Transaction.objects.filter(
            user=self.user,
            category__user=self.user
        )

        summary = calculate_summary(
            transactions
        )

        self.assertEqual(
            summary['income'],
            Decimal('30000.00')
        )

        self.assertEqual(
            summary['expenses'],
            Decimal('800.00')
        )

        self.assertEqual(
            summary['balance'],
            Decimal('29200.00')
        )

    def test_zero_income(self):

        transactions = Transaction.objects.filter(
            pk=self.expense.pk
        )

        summary = calculate_summary(
            transactions
        )

        self.assertIsNone(
            summary['savings_rate']
        )

    def test_monthly_filtering(self):

        Transaction.objects.create(
            user=self.user,
            category=self.food,
            title='Previous Month Expense',
            amount=Decimal('400.00'),
            date=date(2026, 11, 15)
        )

        transactions = get_monthly_transactions(
            self.user,
            self.month
        )

        summary = calculate_summary(
            transactions
        )

        self.assertEqual(
            summary['expenses'],
            Decimal('800.00')
        )

    def test_budget_statuses(self):

        cases = [

            ('500.00', 'Within budget'),

            ('800.00', 'Near limit'),

            ('1000.00', 'Limit reached'),

            ('1100.00', 'Overspent')

        ]

        for amount, expected_status in cases:

            with self.subTest(amount=amount):

                self.expense.amount = Decimal(amount)

                self.expense.save()

                summary = calculate_budget_summary(
                    self.user,
                    self.month
                )

                row = summary['rows'][0]

                self.assertEqual(
                    row['status'],
                    expected_status
                )

                self.assertEqual(
                    row['remaining'],
                    Decimal('1000.00') - Decimal(amount)
                )

    def test_duplicate_budget_constraint(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Budget.objects.create(
                    user=self.user,
                    category=self.food,
                    month=self.month,
                    amount=Decimal('2000.00')
                )

    def test_expense_form(self):

        form = ExpenseForm(
            data={
                'title': 'Lunch',
                'category': self.food.pk,
                'amount': '250.00',
                'date': '2026-12-01'
            },
            user=self.user
        )

        self.assertTrue(
            form.is_valid(),
            form.errors
        )

    def test_other_users_category_rejected(self):

        form = ExpenseForm(
            data={
                'title': 'Invalid Expense',
                'category': self.other_category.pk,
                'amount': '250.00',
                'date': '2026-12-01'
            },
            user=self.user
        )

        self.assertFalse(
            form.is_valid()
        )

        self.assertIn(
            'category',
            form.errors
        )

    def test_duplicate_budget_form(self):

        form = BudgetForm(
            data={
                'category': self.food.pk,
                'month': '2026-12',
                'amount': '1500.00'
            },
            user=self.user
        )

        self.assertFalse(
            form.is_valid()
        )

    def test_create_expense_view(self):

        response = self.client.post(
            reverse('expense_create'),
            {
                'title': 'Electricity Bill',
                'category': self.food.pk,
                'amount': '1200.00',
                'date': '2026-12-01',
                'description': 'Test expense'
            }
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertTrue(
            Transaction.objects.filter(
                user=self.user,
                title='Electricity Bill',
                amount=Decimal('1200.00')
            ).exists()
        )

    def test_update_expense_view(self):

        response = self.client.post(
            reverse(
                'expense_update',
                args=[self.expense.pk]
            ),
            {
                'title': 'Updated Groceries',
                'category': self.food.pk,
                'amount': '900.00',
                'date': '2026-12-01'
            }
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.expense.refresh_from_db()

        self.assertEqual(
            self.expense.amount,
            Decimal('900.00')
        )

    def test_delete_expense_view(self):

        pk = self.expense.pk

        response = self.client.post(
            reverse(
                'expense_delete',
                args=[pk]
            )
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertFalse(
            Transaction.objects.filter(pk=pk).exists()
        )

    def test_transaction_search(self):

        response = self.client.get(
            reverse('transaction_list'),
            {'search': 'groceries'}
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.context['transaction_count'],
            1
        )

        self.assertContains(
            response,
            'Groceries'
        )

    def test_budget_deletion_preserves_expenses(self):

        response = self.client.post(
            reverse(
                'budget_delete',
                args=[self.budget.pk]
            )
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertFalse(
            Budget.objects.filter(
                pk=self.budget.pk
            ).exists()
        )

        self.assertTrue(
            Transaction.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

    def test_other_users_expense_protected(self):

        url = reverse(
            'expense_update',
            args=[self.other_expense.pk]
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            404
        )

        response = self.client.post(
            url,
            {
                'title': 'Unauthorized update',
                'category': self.food.pk,
                'amount': '1.00',
                'date': '2026-12-01'
            }
        )

        self.assertEqual(
            response.status_code,
            404
        )

        self.other_expense.refresh_from_db()

        self.assertEqual(
            self.other_expense.title,
            'Private Expense'
        )

    def test_other_users_budget_protected(self):

        response = self.client.post(
            reverse(
                'budget_delete',
                args=[self.other_budget.pk]
            )
        )

        self.assertEqual(
            response.status_code,
            404
        )

        self.assertTrue(
            Budget.objects.filter(
                pk=self.other_budget.pk
            ).exists()
        )

    def test_transaction_list_isolation(self):

        response = self.client.get(
            reverse('transaction_list')
        )

        self.assertContains(
            response,
            'Groceries'
        )

        self.assertNotContains(
            response,
            'Private Expense'
        )

    def test_get_request_does_not_delete(self):

        response = self.client.get(
            reverse(
                'expense_delete',
                args=[self.expense.pk]
            )
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertTrue(
            Transaction.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

    def test_csrf_protection(self):

        secure_client = Client(
            enforce_csrf_checks=True
        )

        secure_client.force_login(self.user)

        response = secure_client.post(
            reverse(
                'expense_delete',
                args=[self.expense.pk]
            )
        )

        self.assertEqual(
            response.status_code,
            403
        )

        self.assertTrue(
            Transaction.objects.filter(
                pk=self.expense.pk
            ).exists()
        )

    def test_csv_export(self):

        response = self.client.get(
            reverse('export_csv'),
            {
                'month': '2026-12'
            }
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertIn(
            'text/csv',
            response['Content-Type']
        )

        content = response.content.decode(
            'utf-8-sig'
        )

        rows = list(
            csv.DictReader(
                io.StringIO(content)
            )
        )

        titles = {
            row['Title']
            for row in rows
        }

        self.assertEqual(
            titles,
            {
                'Monthly Salary',
                'Groceries'
            }
        )

    def test_optimized_transaction_query(self):

        with self.assertNumQueries(1):

            entries = Transaction.objects.filter(
                user=self.user
            ).select_related('category')

            category_names = [
                entry.category.name
                for entry in entries
            ]

            self.assertEqual(
                len(category_names),
                2
            )

    def setUp(self):

        self.client.force_login(self.user)

class UtilityTests(SimpleTestCase):

    def test_shift_month_year_boundary(self):

        result = shift_month(
            date(2026, 1, 15),
            -1
        )

        self.assertEqual(
            result,
            date(2025, 12, 1)
        )

    def test_csv_formula_protection(self):

        self.assertEqual(
            csv_safe_text('=1+1'),
            "'=1+1"
        )

        self.assertEqual(
            csv_safe_text('Groceries'),
            'Groceries'
        )