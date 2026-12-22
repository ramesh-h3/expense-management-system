from django.db import models
from django.conf import settings
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

# Create your models here.
class Category(models.Model):
    TYPE_CHOICES = [
        ('income', 'Income'),
        ('expense', 'Expense')
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    name = models.CharField(max_length=100)

    type = models.CharField(
        max_length=10,
        choices=TYPE_CHOICES
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name', 'type'],
                name='unique_user_category'
            )
        ]

    def __str__(self):
        return self.name

class Transaction(models.Model):
    user=models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    category=models.ForeignKey(
        Category,
        on_delete=models.RESTRICT
    )

    title=models.CharField(max_length=200)

    amount=models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    date=models.DateField(default=timezone.localdate)

    description=models.TextField(blank=True)

    created_at=models.DateTimeField(auto_now_add=True)

    updated_at=models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-id']

        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name='transaction_positive_amount'
            )
        ]

        indexes = [

            models.Index(
                fields=['user', 'date'],
                name='txn_user_date_idx'
            )

        ]

    def clean(self):
        super().clean()

        if self.category_id and self.user_id:
            if self.category.user_id != self.user_id:
                raise ValidationError({
                    'category': 'select your own category.'
                })

    def __str__(self):
        return self.title

class Budget(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.RESTRICT
    )

    month = models.DateField()

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01'))
        ]
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        ordering = ['-month', 'category__name']

        constraints = [

            models.UniqueConstraint(
                fields=['user', 'category', 'month'],
                name='unique_monthly_category_budget'
            ),

            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name='budget_positive_amount'
            ),

            models.CheckConstraint(
                condition=models.Q(month__day=1),
                name='budget_month_first_day'
            )

        ]

        indexes = [

            models.Index(
                fields=['user', 'month'],
                name='budget_user_month_idx'
            )

        ]

    def clean(self):

        super().clean()

        if self.month and self.month.day != 1:

            raise ValidationError({
                'month': 'Use the first day of the month.'
            })

        if self.category_id and self.user_id:

            if self.category.user_id != self.user_id:

                raise ValidationError({
                    'category': 'Select your own category.'
                })

            if self.category.type != 'expense':

                raise ValidationError({
                    'category': 'Select an expense category.'
                })

    def __str__(self):

        return (
            f"{self.category.name} - "
            f"{self.month.strftime('%B %Y')}"
        )