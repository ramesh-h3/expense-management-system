import csv
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q
from django.db.models.deletion import RestrictedError
from django.utils import timezone
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.http import (
    HttpResponse,
    HttpResponseBadRequest
)

from django.views.decorators.http import require_GET

from .models import Category, Transaction, Budget
from .forms import (
    CategoryForm,
    ExpenseForm,
    IncomeForm,
    TransactionFilterForm,
    BudgetForm,
    MonthFilterForm
)

from .utils import (
    calculate_summary,
    build_chart_data,
    get_monthly_transactions,
    calculate_budget_summary,
    csv_safe_text
)

@login_required
def home(request):

    transactions = Transaction.objects.filter(
        user=request.user,
        category__user=request.user
    ).select_related('category').order_by('-date', '-id')

    categories = Category.objects.filter(
        user=request.user
    )

    # All-time financial calculations

    summary = calculate_summary(transactions)

    # Get current date

    today = timezone.localdate()

    # Retrieve current month's transactions

    monthly_transactions = transactions.filter(
        date__year=today.year,
        date__month=today.month
    )

    # Monthly financial calculations

    monthly_summary = calculate_summary(
        monthly_transactions
    )

    chart_data = build_chart_data(
    transactions,
    today
    )

    budget_summary = calculate_budget_summary(
    request.user,
    today.replace(day=1)
    )

    context = {

        'transactions': transactions[:5],

        'transaction_count': transactions.count(),

        'category_count': categories.count(),

        'total_income': summary['income'],

        'total_expenses': summary['expenses'],

        'balance': summary['balance'],

        'savings_rate': summary['savings_rate'],

        'monthly_income': monthly_summary['income'],

        'monthly_expenses': monthly_summary['expenses'],

        'monthly_balance': monthly_summary['balance'],

        'monthly_savings_rate': monthly_summary['savings_rate'],

        'current_month': today.strftime('%B %Y'),

        'chart_data': chart_data,

        'budget_summary': budget_summary,
    }

    return render(
        request,
        'expenses/home.html',
        context
    )

@login_required
def category_list(request):

    categories = Category.objects.filter(
        user=request.user
    ).order_by('type', 'name')

    context = {
        'categories': categories
    }

    return render(
        request,
        'expenses/category_list.html',
        context
    )

@login_required
def category_create(request):

    if request.method == 'POST':

        form = CategoryForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Category created successfully.'
            )

            return redirect('category_list')

    else:

        form = CategoryForm(user=request.user)

    context = {
        'form': form,
        'page_title': 'Add Category',
        'button_text': 'Save Category',
        'cancel_url': 'category_list'
    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def category_update(request, pk):

    category = get_object_or_404(
    Category,
    pk=pk,
    user=request.user
    )

    if request.method == 'POST':

        form = CategoryForm(
            request.POST,
            instance=category,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Category updated successfully.'
            )

            return redirect('category_list')

    else:

        form = CategoryForm(
            instance=category,
            user=request.user
        )

    context = {
        'form': form,
        'page_title': 'Edit Category',
        'button_text': 'Update Category',
        'cancel_url': 'category_list'
    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def category_delete(request, pk):

    category = get_object_or_404(
    Category,
    pk=pk,
    user=request.user
    )

    if request.method == 'POST':

        try:

            category.delete()

            messages.success(
                request,
                'Category deleted successfully.'
            )

        except RestrictedError:

            messages.error(
                request,
                'Cannot delete a category with existing transactions or budgets.'
            )

        return redirect('category_list')

    context = {
        'object': category,
        'page_title': 'Delete Category',
        'cancel_url': 'category_list'
    }

    return render(
        request,
        'expenses/confirm_delete.html',
        context
    )

@login_required
def expense_list(request):

    expenses = Transaction.objects.filter(
        user=request.user,
        category__user=request.user,
        category__type='expense'
    ).select_related('category').order_by('-date', '-id')

    total_expenses = expenses.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    context = {
        'expenses': expenses,
        'expense_count': expenses.count(),
        'total_expenses': total_expenses
    }

    return render(
        request,
        'expenses/expense_list.html',
        context
    )

@login_required
def expense_create(request):

    if request.method == 'POST':

        form = ExpenseForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Expense added successfully.'
            )

            return redirect('expense_list')

    else:

        form = ExpenseForm(user=request.user)

    context = {
        'form': form,
        'page_title': 'Add Expense',
        'button_text': 'Save Expense',
        'cancel_url': 'expense_list',
        'show_category_link': True
    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def expense_update(request, pk):

    expense = get_object_or_404(
        Transaction,
        pk=pk,
        user=request.user,
        category__user=request.user,
        category__type='expense'
    )

    if request.method == 'POST':

        form = ExpenseForm(
            request.POST,
            instance=expense,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Expense updated successfully.'
            )

            return redirect('expense_list')

    else:

        form = ExpenseForm(
            instance=expense,
            user=request.user
        )

    context = {
        'form': form,
        'page_title': 'Edit Expense',
        'button_text': 'Update Expense',
        'cancel_url': 'expense_list',
        'show_category_link': True
    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def expense_delete(request, pk):

    expense = get_object_or_404(
        Transaction,
        pk=pk,
        user=request.user,
        category__user=request.user,
        category__type='expense'
    )

    if request.method == 'POST':

        expense.delete()

        messages.success(
            request,
            'Expense deleted successfully.'
        )

        return redirect('expense_list')

    context = {
        'object': expense,
        'page_title': 'Delete Expense',
        'cancel_url': 'expense_list'
    }

    return render(
        request,
        'expenses/confirm_delete.html',
        context
    )

@login_required
def income_list(request):

    incomes = Transaction.objects.filter(
        user=request.user,
        category__user=request.user,
        category__type='income'
    ).select_related('category').order_by('-date', '-id')

    total_income = incomes.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    context = {
        'incomes': incomes,
        'income_count': incomes.count(),
        'total_income': total_income
    }

    return render(
        request,
        'expenses/income_list.html',
        context
    )

@login_required
def income_create(request):

    if request.method == 'POST':

        form = IncomeForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Income added successfully.'
            )

            return redirect('income_list')

    else:

        form = IncomeForm(user=request.user)

    context = {
        'form': form,
        'page_title': 'Add Income',
        'button_text': 'Save Income',
        'cancel_url': 'income_list',
        'show_category_link': True
    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def income_update(request, pk):

    income = get_object_or_404(
        Transaction,
        pk=pk,
        user=request.user,
        category__user=request.user,
        category__type='income'
    )

    if request.method == 'POST':

        form = IncomeForm(
            request.POST,
            instance=income,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Income updated successfully.'
            )

            return redirect('income_list')

    else:

        form = IncomeForm(
            instance=income,
            user=request.user
        )

    context = {
        'form': form,
        'page_title': 'Edit Income',
        'button_text': 'Update Income',
        'cancel_url': 'income_list',
        'show_category_link': True
    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def income_delete(request, pk):

    income = get_object_or_404(
        Transaction,
        pk=pk,
        user=request.user,
        category__user=request.user,
        category__type='income'
    )

    if request.method == 'POST':

        income.delete()

        messages.success(
            request,
            'Income deleted successfully.'
        )

        return redirect('income_list')

    context = {
        'object': income,
        'page_title': 'Delete Income',
        'cancel_url': 'income_list'
    }

    return render(
        request,
        'expenses/confirm_delete.html',
        context
    )

@login_required
def transaction_list(request):

    transactions = Transaction.objects.filter(
        user=request.user,
        category__user=request.user
    ).select_related('category').order_by('-date', '-id')

    filter_form = TransactionFilterForm(
        request.GET,
        user=request.user
    )

    if filter_form.is_valid():

        data = filter_form.cleaned_data

        search = data.get('search')
        transaction_type = data.get('type')
        category = data.get('category')
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        sort = data.get('sort')

        # Search

        if search:

            transactions = transactions.filter(

                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(category__name__icontains=search)

            )

        # Type filter

        if transaction_type:

            transactions = transactions.filter(
                category__type=transaction_type
            )

        # Category filter

        if category:

            transactions = transactions.filter(
                category=category
            )

        # Start date filter

        if start_date:

            transactions = transactions.filter(
                date__gte=start_date
            )

        # End date filter

        if end_date:

            transactions = transactions.filter(
                date__lte=end_date
            )

        # Sorting

        sort_options = {
            'newest': ('-date', '-id'),
            'oldest': ('date', 'id'),
            'highest': ('-amount', '-id'),
            'lowest': ('amount', 'id')
        }

        transactions = transactions.order_by(
            *sort_options.get(
                sort,
                ('-date', '-id')
            )
        )

    else:

        transactions = transactions.none()

    # Calculate totals before pagination

    filtered_summary = calculate_summary(transactions)

    # Pagination

    paginator = Paginator(transactions, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    context = {
        'transactions': page_obj,
        'page_obj': page_obj,
        'transaction_count': paginator.count,
        'filter_form': filter_form,
        'filtered_summary': filtered_summary
    }

    return render(
        request,
        'expenses/transaction_list.html',
        context
    )

def get_selected_month(request):

    current_month = timezone.localdate().strftime('%Y-%m')

    selected_value = request.GET.get(
        'month',
        current_month
    )

    month_form = MonthFilterForm({
        'month': selected_value
    })

    if month_form.is_valid():

        month = month_form.cleaned_data['month']

        if 1900 <= month.year <= 2100:

            return month_form, month

        month_form.add_error(
            'month',
            'Select a year between 1900 and 2100.'
        )

    return month_form, None

@login_required
def budget_list(request):

    month_form, month = get_selected_month(request)

    summary = None

    if month is not None:

        summary = calculate_budget_summary(
            request.user,
            month
        )

    context = {
        'month_form': month_form,
        'month': month,
        'summary': summary
    }

    return render(
        request,
        'expenses/budget_list.html',
        context
    )

def budget_form_view(request, budget=None):

    editing = budget is not None

    if request.method == 'POST':

        form = BudgetForm(
            request.POST,
            instance=budget,
            user=request.user
        )

        if form.is_valid():

            try:

                with transaction.atomic():

                    saved_budget = form.save()

            except IntegrityError:

                form.add_error(
                    None,
                    'Unable to save this budget. A duplicate may already exist.'
                )

            else:

                if editing:

                    messages.success(
                        request,
                        'Budget updated successfully.'
                    )

                else:

                    messages.success(
                        request,
                        'Budget created successfully.'
                    )

                url = reverse('budget_list')

                month = saved_budget.month.strftime(
                    '%Y-%m'
                )

                return redirect(
                    f'{url}?month={month}'
                )

    else:

        form = BudgetForm(
            instance=budget,
            user=request.user
        )

    context = {

        'form': form,

        'page_title': (
            'Edit Budget' if editing else 'Add Budget'
        ),

        'button_text': (
            'Update Budget' if editing else 'Save Budget'
        ),

        'cancel_url': 'budget_list',

        'show_category_link': True

    }

    return render(
        request,
        'expenses/form.html',
        context
    )

@login_required
def budget_create(request):

    return budget_form_view(request)

@login_required
def budget_update(request, pk):

    budget = get_object_or_404(
        Budget,
        pk=pk,
        user=request.user,
        category__user=request.user,
        category__type='expense'
    )

    return budget_form_view(
        request,
        budget=budget
    )

@login_required
def budget_delete(request, pk):

    budget = get_object_or_404(
        Budget,
        pk=pk,
        user=request.user,
        category__user=request.user,
        category__type='expense'
    )

    if request.method == 'POST':

        month = budget.month.strftime('%Y-%m')

        budget.delete()

        messages.success(
            request,
            'Budget deleted successfully.'
        )

        url = reverse('budget_list')

        return redirect(
            f'{url}?month={month}'
        )

    context = {

        'object': budget,

        'page_title': 'Delete Budget',

        'cancel_url': 'budget_list'

    }

    return render(
        request,
        'expenses/confirm_delete.html',
        context
    )

@login_required
def report_list(request):

    month_form, month = get_selected_month(request)

    context = {
        'month_form': month_form,
        'month': month
    }

    if month is not None:

        transactions = get_monthly_transactions(
            request.user,
            month
        )

        summary = calculate_summary(
            transactions
        )

        category_totals = (

            transactions

            .order_by()

            .values(
                'category__name',
                'category__type'
            )

            .annotate(
                total=Sum('amount')
            )

            .order_by(
                'category__type',
                '-total'
            )

        )

        context.update({

            'transactions': transactions,

            'summary': summary,

            'transaction_count': transactions.count(),

            'category_totals': category_totals

        })

    return render(
        request,
        'expenses/report_list.html',
        context
    )

@login_required
@require_GET
def export_csv(request):

    month_form, month = get_selected_month(request)

    if month is None:

        return HttpResponseBadRequest(
            'Invalid report month.'
        )

    transactions = get_monthly_transactions(
        request.user,
        month
    )

    filename = (
        f"expense_report_{month.strftime('%Y_%m')}.csv"
    )

    response = HttpResponse(
        content_type='text/csv; charset=utf-8'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="{filename}"'
    )

    response['Cache-Control'] = 'private, no-store'

    # Help spreadsheet programs detect UTF-8

    response.write('\ufeff')

    writer = csv.writer(
        response,
        quoting=csv.QUOTE_ALL
    )

    # CSV header

    writer.writerow([

        'Title',

        'Category',

        'Type',

        'Amount (INR)',

        'Date',

        'Description'

    ])

    # Financial records

    for entry in transactions:

        writer.writerow([

            csv_safe_text(entry.title),

            csv_safe_text(entry.category.name),

            entry.category.get_type_display(),

            format(entry.amount, '.2f'),

            entry.date.isoformat(),

            csv_safe_text(entry.description)

        ])

    return response