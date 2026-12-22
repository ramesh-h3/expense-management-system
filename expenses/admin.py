from django.contrib import admin
from .models import Category, Transaction, Budget

# Register your models here.

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display=('id', 'name', 'type', 'user')
    list_filter=('type',)
    search_fields=('name', 'user__username')

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display=('id', 'title', 'amount', 'category', 'user', 'date')
    list_filter=('category__type', 'category', 'date')
    search_fields=('title', 'user__username')
    ordering=('-date',)
    list_per_page=20

@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):

    list_display = (
        'category',
        'user',
        'month',
        'amount'
    )

    list_filter = ('month', 'category')

    search_fields = (
        'category__name',
        'user__username'
    )

admin.site.site_header = 'ExpenseTrack Administration'
admin.site.site_title = 'ExpenseTrack Admin'
admin.site.index_title = 'Expense Management System'