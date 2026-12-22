from django import forms
from .models import Category, Transaction, Budget
from django.utils import timezone


class CategoryForm(forms.ModelForm):

    class Meta:
        model = Category

        fields = ['name', 'type']

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter category name'
            }),

            'type': forms.Select(attrs={
                'class': 'form-select'
            })
        }

    def __init__(self, *args, user, **kwargs):

        super().__init__(*args, **kwargs)

        self.user = user
        self.instance.user = user

        if self.instance.pk:
            self.fields['type'].disabled = True

    def clean(self):

        cleaned_data = super().clean()

        name = cleaned_data.get('name')
        category_type = cleaned_data.get('type')

        if name and category_type:

            name = name.strip()

            categories = Category.objects.filter(
                user=self.user,
                name__iexact=name,
                type=category_type
            ).exclude(pk=self.instance.pk)

            if categories.exists():

                self.add_error(
                    'name',
                    'This category already exists.'
                )

            else:
                cleaned_data['name'] = name

        return cleaned_data

class ExpenseForm(forms.ModelForm):

    transaction_type = 'expense'

    class Meta:
        model = Transaction

        fields = [
            'title',
            'category',
            'amount',
            'date',
            'description'
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter transaction title'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter amount',
                'min': '0.01',
                'step': '0.01'
            }),

            'date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional description'
            })
        }

    def __init__(self, *args, user, **kwargs):

        super().__init__(*args, **kwargs)

        self.instance.user = user

        self.fields['category'].queryset = (
            Category.objects.filter(
                user=user,
                type=self.transaction_type
            ).order_by('name')
        )

class IncomeForm(ExpenseForm):

    transaction_type = 'income'

class TransactionFilterForm(forms.Form):

    search = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search transactions...'
        })
    )

    type = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Types'),
            ('income', 'Income'),
            ('expense', 'Expense')
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        required=False,
        empty_label='All Categories',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    start_date = forms.DateField(
        required=False,
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={
                'class': 'form-control',
                'type': 'date'
            }
        )
    )

    end_date = forms.DateField(
        required=False,
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={
                'class': 'form-control',
                'type': 'date'
            }
        )
    )

    sort = forms.ChoiceField(
        required=False,
        choices=[
            ('newest', 'Newest First'),
            ('oldest', 'Oldest First'),
            ('highest', 'Highest Amount'),
            ('lowest', 'Lowest Amount')
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    def __init__(self, *args, user, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['category'].queryset = (
            Category.objects.filter(
                user=user
            ).order_by('name', 'type')
        )

    def clean(self):

        cleaned_data = super().clean()

        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date:

            if start_date > end_date:

                self.add_error(
                    'end_date',
                    'End date must not be before start date.'
                )

        return cleaned_data

class BudgetForm(forms.ModelForm):

    month = forms.DateField(
        input_formats=['%Y-%m'],

        widget=forms.DateInput(
            format='%Y-%m',
            attrs={
                'class': 'form-control',
                'type': 'month'
            }
        )
    )

    class Meta:

        model = Budget

        fields = [
            'category',
            'month',
            'amount'
        ]

        widgets = {

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0.01',
                'step': '0.01',
                'placeholder': 'Enter budget amount'
            })

        }

    def __init__(self, *args, user, **kwargs):

        super().__init__(*args, **kwargs)

        self.instance.user = user

        self.fields['category'].queryset = (
            Category.objects.filter(
                user=user,
                type='expense'
            ).order_by('name')
        )

        if not self.instance.pk:

            self.initial.setdefault(
                'month',
                timezone.localdate().replace(day=1)
            )

    def clean_month(self):

        month = self.cleaned_data['month']

        if not 1900 <= month.year <= 2100:

            raise forms.ValidationError(
                'Select a year between 1900 and 2100.'
            )

        return month

    def clean(self):

        cleaned_data = super().clean()

        category = cleaned_data.get('category')
        month = cleaned_data.get('month')

        if category and month:

            duplicate = Budget.objects.filter(
                user=self.instance.user,
                category=category,
                month=month
            ).exclude(pk=self.instance.pk)

            if duplicate.exists():

                self.add_error(
                    'category',
                    'A budget already exists for this category and month.'
                )

        return cleaned_data

class MonthFilterForm(forms.Form):

    month = forms.DateField(

        input_formats=['%Y-%m'],

        widget=forms.DateInput(
            format='%Y-%m',
            attrs={
                'class': 'form-control',
                'type': 'month'
            }
        )

    )