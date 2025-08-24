from django import forms

class LoginForm(forms.Form):
    username = forms.CharField(label="Roll No / Name", max_length=100)
    password = forms.CharField(widget=forms.PasswordInput)
