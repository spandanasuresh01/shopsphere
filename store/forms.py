from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password1", "password2"]


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]


class CheckoutForm(forms.Form):
    shipping_address = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "House no, street, city, state, PIN"})
    )
    payment_method = forms.ChoiceField(
        choices=[("cod", "Cash on Delivery"), ("razorpay", "Razorpay (if configured)")]
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
