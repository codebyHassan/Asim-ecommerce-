# affiliates/forms.py

from django import forms
from .models import AffiliateProfile


class AffiliateRegistrationForm(forms.ModelForm):
    """
    Form for users to apply as affiliates.
    """
    class Meta:
        model = AffiliateProfile
        fields = [
            'bank_account_title',
            'bank_name',
            'iban_account_number',
            'phone',
        ]
        widgets = {
            'bank_account_title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Account holder name',
            }),
            'bank_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g. HBL, Meezan, JazzCash',
            }),
            'iban_account_number': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'PK00XXXX0000000000000000',
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+92 3XX XXXXXXX',
            }),
        }


class WithdrawalRequestForm(forms.Form):
    """
    Form for affiliate to request a withdrawal.
    """
    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-input',
            'placeholder': 'Minimum ₨100',
        })
    )


class AffiliateUserRegistrationForm(forms.ModelForm):
    """
    Combined User and Affiliate Profile registration form.
    """
    # User fields
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Choose a username'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Enter your email'}))
    first_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'First name'}))
    last_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Last name'}))
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={'class': 'form-input', 'placeholder': 'Create a password'}))
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput(attrs={'class': 'form-input', 'placeholder': 'Confirm password'}))

    # Affiliate fields
    phone = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Enter phone number'})) 
    payment_method = forms.ChoiceField(
        choices=[('bank', 'Bank Transfer')],
        widget=forms.Select(attrs={'class': 'form-input'})
    )
    bank_account_title = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Account holder name'}))
    bank_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Bank Name (e.g. HBL)'}))
    iban_account_number = forms.CharField(label="Account Number / IBAN", widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Account Number'}))

    class Meta:
        model = AffiliateProfile
        fields = ['bank_account_title', 'bank_name', 'iban_account_number', 'phone']
    
    def clean_email(self):
        from django.contrib.auth.models import User
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error('password2', "Passwords do not match")
        return cleaned_data

    def save(self, commit=True):
        from django.contrib.auth.models import User
        
        # Create User
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password1'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name']
        )
        
        # Create Affiliate Profile
        profile = super().save(commit=False)
        profile.user = user
        if commit:
            profile.save()
        return user
