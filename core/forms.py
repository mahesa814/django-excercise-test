from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Campaign, ChatMessage, Comment, CustomUser, Donation


class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("username", "email", "user_type")


class CampaignForm(forms.ModelForm):
    class Meta:
        model = Campaign
        fields = ["title", "description", "funding_goal"]


class DonationForm(forms.ModelForm):
    class Meta:
        model = Donation
        fields = ["amount"]


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Add a comment...",
                }
            )
        }
        labels = {"text": ""}


class ChatMessageForm(forms.ModelForm):
    class Meta:
        model = ChatMessage
        fields = ["message"]
        widgets = {
            "message": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Type your message...",
                    "autocomplete": "off",
                }
            )
        }
        labels = {"message": ""}
