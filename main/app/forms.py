from django import forms
from .models import Order, Review, Product, Category
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            'full_name', 'phone', 'email', 'address',
            'delivery_method', 'payment_method', 'comment'
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Иванова Анна Петровна'}),
            'phone': forms.TextInput(attrs={'placeholder': '+7 (999) 000-00-00'}),
            'email': forms.EmailInput(attrs={'placeholder': 'example@mail.ru'}),
            'address': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Город, улица, дом, квартира или индекс ПВЗ'}),
            'comment': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Пожелания к заказу'}),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.Select(choices=[
                (5, '5 — Отлично'),
                (4, '4 — Хорошо'),
                (3, '3 — Нормально'),
                (2, '2 — Плохо'),
                (1, '1 — Ужасно'),
            ]),
            'text': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Расскажите о качестве банта, материале и креплении...'
            }),
        }

class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'example@mail.ru'})
    )
    phone = forms.CharField(
        max_length=30, required=False,
        widget=forms.TextInput(attrs={'placeholder': '+7 (999) 000-00-00'})
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'phone')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile = user.profile
            profile.phone = self.cleaned_data.get('phone', '')
            profile.save()
        return user


class ProductForm(forms.ModelForm):
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.all().order_by('name'),
        widget=forms.CheckboxSelectMultiple,
        label='Категории',
        required=True,
        help_text='Можно выбрать несколько категорий',
    )

    class Meta:
        model = Product
        fields = [
            'name', 'slug', 'categories', 'description', 'color', 'size',
            'material', 'attachment_type', 'package_type', 'price',
            'old_price', 'stock', 'image', 'is_new', 'is_bestseller', 'is_active'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class OrderStatusForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['status']
        widgets = {
            'status': forms.Select(),
        }