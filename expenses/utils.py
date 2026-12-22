from decimal import Decimal
from django.db.models import Sum, Q
from datetime import date
from django.db.models.functions import TruncMonth
from .models import Budget, Transaction


def calculate_summary(transactions):

    totals = transactions.aggregate(

        income=Sum(
            'amount',
            filter=Q(category__type='income'),
            default=Decimal('0.00')
        ),

        expenses=Sum(
            'amount',
            filter=Q(category__type='expense'),
            default=Decimal('0.00')
        )
    )

    total_income = totals['income']

    total_expenses = totals['expenses']

    balance = total_income - total_expenses

    if total_income > 0:

        savings_rate = (
            balance / total_income
        ) * Decimal('100')

    else:

        savings_rate = None

    return {
        'income': total_income,
        'expenses': total_expenses,
        'balance': balance,
        'savings_rate': savings_rate
    }

def shift_month(current_date, offset):

    month_index = (
        current_date.year * 12
        + current_date.month - 1
        + offset
    )

    year, month = divmod(month_index, 12)

    return date(year, month + 1, 1)

def build_chart_data(transactions, today):

    # Generate the last six calendar months

    months = [
        shift_month(today, offset)
        for offset in range(-5, 1)
    ]

    next_month = shift_month(today, 1)

    # Group transactions by month

    monthly_rows = (

        transactions.filter(
            date__gte=months[0],
            date__lt=next_month
        )

        .order_by()

        .annotate(
            month=TruncMonth('date')
        )

        .values('month')

        .annotate(

            income=Sum(
                'amount',
                filter=Q(category__type='income'),
                default=Decimal('0.00')
            ),

            expenses=Sum(
                'amount',
                filter=Q(category__type='expense'),
                default=Decimal('0.00')
            )

        )

        .order_by('month')

    )

    # Create a dictionary for fast lookups

    monthly_lookup = {
        row['month']: row
        for row in monthly_rows
    }

    monthly_data = {
        'labels': [],
        'income': [],
        'expenses': []
    }

    for month in months:

        row = monthly_lookup.get(month, {})

        monthly_data['labels'].append(
            month.strftime('%b %Y')
        )

        monthly_data['income'].append(
            float(row.get('income', 0))
        )

        monthly_data['expenses'].append(
            float(row.get('expenses', 0))
        )

    # Current month's expense distribution

    category_rows = (

        transactions.filter(
            category__type='expense',
            date__gte=months[-1],
            date__lt=next_month
        )

        .order_by()

        .values('category__name')

        .annotate(
            total=Sum('amount')
        )

        .order_by('-total', 'category__name')

    )

    category_data = {
        'labels': [],
        'amounts': []
    }

    for row in category_rows:

        category_data['labels'].append(
            row['category__name']
        )

        category_data['amounts'].append(
            float(row['total'])
        )

    return {
        'monthly': monthly_data,
        'categories': category_data
    }

def get_monthly_transactions(user, month):

    next_month = shift_month(month, 1)

    return Transaction.objects.filter(
        user=user,
        category__user=user,
        date__gte=month,
        date__lt=next_month
    ).select_related('category').order_by(
        '-date', '-id'
    )

def calculate_budget_summary(user, month):

    budgets = Budget.objects.filter(
        user=user,
        category__user=user,
        category__type='expense',
        month=month
    ).select_related('category')

    monthly_expenses = get_monthly_transactions(
        user,
        month
    ).filter(
        category__type='expense'
    )

    spending_rows = (

        monthly_expenses

        .order_by()

        .values('category_id')

        .annotate(
            spent=Sum('amount')
        )

    )

    spending_lookup = {

        row['category_id']: row['spent']

        for row in spending_rows

    }

    rows = []

    total_budget = Decimal('0.00')

    budgeted_spending = Decimal('0.00')

    warning_count = 0

    overspent_count = 0

    for budget in budgets:

        spent = spending_lookup.get(
            budget.category_id,
            Decimal('0.00')
        )

        remaining = budget.amount - spent

        usage = (
            spent / budget.amount
        ) * Decimal('100')

        if spent > budget.amount:

            status = 'Overspent'
            color = 'danger'
            overspent_count += 1

        elif spent == budget.amount:

            status = 'Limit reached'
            color = 'warning'
            warning_count += 1

        elif usage >= 80:

            status = 'Near limit'
            color = 'warning'
            warning_count += 1

        else:

            status = 'Within budget'
            color = 'success'

        rows.append({

            'budget': budget,

            'spent': spent,

            'remaining': remaining,

            'usage': usage,

            'progress': min(usage, Decimal('100')),

            'status': status,

            'color': color,

            'overspent_amount': max(
                -remaining,
                Decimal('0.00')
            ),

        })

        total_budget += budget.amount

        budgeted_spending += spent

    total_spending = sum(
        spending_lookup.values(),
        Decimal('0.00')
    )

    return {

        'rows': rows,

        'total_budget': total_budget,

        'budgeted_spending': budgeted_spending,

        'total_spending': total_spending,

        'unbudgeted_spending': (
            total_spending - budgeted_spending
        ),

        'total_remaining': (
            total_budget - budgeted_spending
        ),

        'warning_count': warning_count,

        'overspent_count': overspent_count

    }

def csv_safe_text(value):

    value = str(value or '')

    dangerous_prefixes = (
        '=', '+', '-', '@',
        '\t', '\r', '\n',
        '＝', '＋', '－', '＠'
    )

    if (
        value.startswith(dangerous_prefixes)
        or value.lstrip().startswith(dangerous_prefixes)
    ):

        return "'" + value

    return value