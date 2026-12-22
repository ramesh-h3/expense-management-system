from django.urls import path
from . import views


urlpatterns = [

    # Dashboard
    path(
        '',
        views.home,
        name='home'
    ),

    # Category Management
    path(
        'categories/',
        views.category_list,
        name='category_list'
    ),

    path(
        'categories/add/',
        views.category_create,
        name='category_create'
    ),

    path(
        'categories/<int:pk>/edit/',
        views.category_update,
        name='category_update'
    ),

    path(
        'categories/<int:pk>/delete/',
        views.category_delete,
        name='category_delete'
    ),

    # Expense Management
    path(
        'expenses/',
        views.expense_list,
        name='expense_list'
    ),

    path(
        'expenses/add/',
        views.expense_create,
        name='expense_create'
    ),

    path(
        'expenses/<int:pk>/edit/',
        views.expense_update,
        name='expense_update'
    ),

    path(
        'expenses/<int:pk>/delete/',
        views.expense_delete,
        name='expense_delete'
    ),

    # Income Management

    path(
        'income/',
        views.income_list,
        name='income_list'
    ),

    path(
        'income/add/',
        views.income_create,
        name='income_create'
    ),

    path(
        'income/<int:pk>/edit/',
        views.income_update,
        name='income_update'
    ),

    path(
        'income/<int:pk>/delete/',
        views.income_delete,
        name='income_delete'
    ),

    # Combined Transactions

    path(
        'transactions/',
        views.transaction_list,
        name='transaction_list'
    ),

    # Budget Management

    path(
        'budgets/',
        views.budget_list,
        name='budget_list'
    ),

    path(
        'budgets/add/',
        views.budget_create,
        name='budget_create'
    ),

    path(
        'budgets/<int:pk>/edit/',
        views.budget_update,
        name='budget_update'
    ),

    path(
        'budgets/<int:pk>/delete/',
        views.budget_delete,
        name='budget_delete'
    ),

    # Financial Reports

    path(
        'reports/',
        views.report_list,
        name='report_list'
    ),

    path(
        'reports/export/',
        views.export_csv,
        name='export_csv'
    ),

]