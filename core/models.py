from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (("seeker", "Seeker"), ("patron", "Patron"), ("admin", "Admin"))
    user_type = models.CharField(
        max_length=10, choices=USER_TYPE_CHOICES, default="patron"
    )


class Campaign(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("active", "Active"),
        ("completed", "Completed"),
        ("rejected", "Rejected"),
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    funding_goal = models.DecimalField(max_digits=10, decimal_places=2)
    amount_raised = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    seeker = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="campaigns"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")

    def __str__(self):
        return self.title


class Donation(models.Model):
    STATUS_CHOICES = (
        ("pending_verification", "Pending Verification"),
        ("confirmed", "Confirmed"),
    )
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="donations"
    )
    donor = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="donations"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=25, choices=STATUS_CHOICES, default="pending_verification"
    )

    def __str__(self):
        return f"${self.amount} for {self.campaign.title} by {self.donor.username}"


class Comment(models.Model):
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="comments"
    )
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="comments"
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Comment by {self.user.username} on {self.campaign.title}"


class ChatMessage(models.Model):
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="chat_messages"
    )
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="chat_messages"
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Chat by {self.user.username} on {self.campaign.title}"
