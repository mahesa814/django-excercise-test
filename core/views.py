import json

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    CampaignForm,
    ChatMessageForm,
    CommentForm,
    CustomUserCreationForm,
    DonationForm,
)
from .models import Campaign, ChatMessage, Comment, Donation


def home(request):
    campaigns = Campaign.objects.filter(status="active")
    return render(request, "home.html", {"campaigns": campaigns})


def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = CustomUserCreationForm()
    return render(request, "registration/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("home")
    else:
        form = AuthenticationForm()
    return render(request, "registration/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("home")


def campaign_list(request):
    campaigns = Campaign.objects.filter(status="active")
    return render(request, "campaign_list.html", {"campaigns": campaigns})


def campaign_detail(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    comments = campaign.comments.all().select_related("user")

    # Handle donation form submission
    if (
        request.method == "POST"
        and "donation_submit" in request.POST
        and request.user.is_authenticated
        and request.user.user_type == "patron"
    ):
        form = DonationForm(request.POST)
        if form.is_valid():
            donation = form.save(commit=False)
            donation.campaign = campaign
            donation.donor = request.user
            donation.save()
            messages.success(
                request,
                "Donation submitted successfully! It is pending admin verification.",
            )
            return redirect("campaign_detail", pk=pk)

    # Handle comment form submission
    elif (
        request.method == "POST"
        and "comment_submit" in request.POST
        and request.user.is_authenticated
        and request.user.user_type in ["patron", "seeker"]
    ):
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.campaign = campaign
            comment.user = request.user
            comment.save()
            messages.success(request, "Comment posted successfully!")
            return redirect("campaign_detail", pk=pk)
    else:
        form = DonationForm()
        comment_form = CommentForm()

    # Initialize forms if not POST
    if request.method != "POST":
        form = DonationForm()
        comment_form = CommentForm()

    context = {
        "campaign": campaign,
        "form": form,
        "comment_form": comment_form,
        "comments": comments,
    }
    return render(request, "campaign_detail.html", context)


@login_required
def post_comment(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)

    if request.method == "POST" and request.user.user_type in ["patron", "seeker"]:
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.campaign = campaign
            comment.user = request.user
            comment.save()

            # Return the new comment HTML for HTMX
            context = {"comment": comment, "user": request.user}
            return render(request, "partials/comment_item.html", context)

    # If form is invalid, return empty response
    return render(
        request,
        "partials/comment_form.html",
        {"comment_form": comment_form, "campaign": campaign},
    )


@login_required
def campaign_create(request):
    if request.user.user_type != "seeker":
        return redirect("home")
    if request.method == "POST":
        form = CampaignForm(request.POST)
        if form.is_valid():
            campaign = form.save(commit=False)
            campaign.seeker = request.user
            campaign.save()
            return redirect("campaign_detail", pk=campaign.pk)
    else:
        form = CampaignForm()
    return render(request, "campaign_form.html", {"form": form})


@login_required
def campaign_edit(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)

    # Only allow the seeker who created the campaign to edit it
    if request.user != campaign.seeker:
        messages.error(request, "You can only edit your own campaigns.")
        return redirect("campaign_detail", pk=pk)

    if request.method == "POST":
        form = CampaignForm(request.POST, instance=campaign)
        if form.is_valid():
            form.save()
            messages.success(request, "Campaign updated successfully!")
            return redirect("campaign_detail", pk=pk)
    else:
        form = CampaignForm(instance=campaign)

    return render(
        request,
        "campaign_form.html",
        {"form": form, "campaign": campaign, "is_edit": True},
    )


@login_required
def my_campaigns(request):
    if request.user.user_type != "seeker":
        return redirect("home")

    campaigns = Campaign.objects.filter(seeker=request.user).order_by("-created_at")

    status_counts = {
        "active": campaigns.filter(status="active").count(),
        "pending": campaigns.filter(status="pending").count(),
        "completed": campaigns.filter(status="completed").count(),
        "rejected": campaigns.filter(status="rejected").count(),
    }

    context = {"campaigns": campaigns, "status_counts": status_counts}
    return render(request, "my_campaigns.html", context)


def is_admin(user):
    return user.is_authenticated and user.user_type == "admin"


@user_passes_test(is_admin)
def admin_dashboard(request):
    pending_campaigns = Campaign.objects.filter(status="pending")
    pending_donations = Donation.objects.filter(status="pending_verification")
    all_campaigns = (
        Campaign.objects.all().select_related("seeker").order_by("-created_at")
    )
    context = {
        "pending_campaigns": pending_campaigns,
        "pending_donations": pending_donations,
        "all_campaigns": all_campaigns,
    }
    return render(request, "admin_dashboard.html", context)


@user_passes_test(is_admin)
def approve_campaign(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    campaign.status = "active"
    campaign.save()
    return redirect("admin_dashboard")


@user_passes_test(is_admin)
def reject_campaign(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    campaign.status = "rejected"
    campaign.save()
    return redirect("admin_dashboard")


@user_passes_test(is_admin)
def change_campaign_status(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    if request.method == "POST":
        new_status = request.POST.get("status")
        if new_status in dict(Campaign.STATUS_CHOICES):
            campaign.status = new_status
            campaign.save()
            messages.success(
                request, f"Campaign status changed to {campaign.get_status_display()}"
            )
        else:
            messages.error(request, "Invalid status")
    return redirect("admin_dashboard")


@user_passes_test(is_admin)
def confirm_donation(request, pk):
    donation = get_object_or_404(Donation, pk=pk)
    donation.status = "confirmed"
    donation.save()
    # Update campaign amount
    donation.campaign.amount_raised += donation.amount
    donation.campaign.save()

    # Post notification in chat
    notification_message = f"🎉 Great news! A donation of ${donation.amount} from {donation.donor.username} has been confirmed!"
    chat_message = ChatMessage.objects.create(
        campaign=donation.campaign, user=request.user, message=notification_message
    )

    # Broadcast to WebSocket
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"chat_{donation.campaign.id}",
        {
            "type": "chat_message",
            "message": notification_message,
            "username": request.user.username,
            "user_type": request.user.user_type,
            "timestamp": chat_message.created_at.strftime("%b %d, %Y %I:%M %p"),
        },
    )

    return redirect("admin_dashboard")


@login_required
def my_donations(request):
    if request.user.user_type != "patron":
        return redirect("home")
    donations = (
        Donation.objects.filter(donor=request.user)
        .select_related("campaign")
        .order_by("-created_at")
    )

    total_amount = donations.aggregate(Sum("amount"))["amount__sum"] or 0
    confirmed_amount = (
        donations.filter(status="confirmed").aggregate(Sum("amount"))["amount__sum"]
        or 0
    )
    pending_amount = total_amount - confirmed_amount

    context = {
        "donations": donations,
        "total_amount": total_amount,
        "confirmed_amount": confirmed_amount,
        "pending_amount": pending_amount,
    }
    return render(request, "my_donations.html", context)


@login_required
def campaign_donations(request):
    if request.user.user_type != "seeker":
        return redirect("home")

    donations = (
        Donation.objects.filter(campaign__seeker=request.user)
        .select_related("campaign", "donor")
        .order_by("-created_at")
    )

    total_amount = donations.aggregate(Sum("amount"))["amount__sum"] or 0
    confirmed_amount = (
        donations.filter(status="confirmed").aggregate(Sum("amount"))["amount__sum"]
        or 0
    )
    pending_amount = total_amount - confirmed_amount

    context = {
        "donations": donations,
        "total_amount": total_amount,
        "confirmed_amount": confirmed_amount,
        "pending_amount": pending_amount,
    }
    return render(request, "campaign_donations.html", context)


@login_required
def delete_donation(request, pk):
    donation = get_object_or_404(Donation, pk=pk)

    # Check if the user is the donor
    if donation.donor != request.user:
        messages.error(request, "You can only delete your own donations.")
        return redirect("my_donations")

    # Only allow deletion of pending donations
    if donation.status == "confirmed":
        messages.error(request, "Cannot delete confirmed donations.")
        return redirect("my_donations")

    if request.method == "POST":
        donation.delete()
        messages.success(request, "Donation deleted successfully.")
        return redirect("my_donations")

    return render(request, "confirm_delete_donation.html", {"donation": donation})


@login_required
def delete_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    campaign_pk = comment.campaign.pk

    # Check if the user is the comment author
    if comment.user != request.user:
        messages.error(request, "You can only delete your own comments.")
        return redirect("campaign_detail", pk=campaign_pk)

    comment.delete()
    messages.success(request, "Comment deleted successfully.")
    return redirect("campaign_detail", pk=campaign_pk)


def campaign_chat(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)

    chat_messages = campaign.chat_messages.all().select_related("user")[
        :50
    ]  # Last 50 messages
    chat_form = ChatMessageForm()

    # Check if user can send messages (authenticated patrons, seekers, and admins)
    can_send_messages = request.user.is_authenticated and request.user.user_type in [
        "patron",
        "seeker",
        "admin",
    ]

    # Get pending donations for this campaign (for admin commands)
    pending_donations = []
    if request.user.is_authenticated and request.user.user_type == "admin":
        pending_donations = campaign.donations.filter(
            status="pending_verification"
        ).select_related("donor")

    context = {
        "campaign": campaign,
        "chat_messages": chat_messages,
        "chat_form": chat_form,
        "can_send_messages": can_send_messages,
        "pending_donations": pending_donations,
    }
    return render(request, "campaign_chat.html", context)


@login_required
def send_chat_message(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)

    if request.method == "POST" and request.user.user_type in ["patron", "seeker"]:
        chat_form = ChatMessageForm(request.POST)
        if chat_form.is_valid():
            chat_message = chat_form.save(commit=False)
            chat_message.campaign = campaign
            chat_message.user = request.user
            chat_message.save()

            # Return the new message HTML for HTMX
            context = {"message": chat_message, "user": request.user}
            return render(request, "partials/chat_message.html", context)

    # If form is invalid, return empty response
    return render(
        request,
        "partials/chat_form.html",
        {"chat_form": chat_form, "campaign": campaign},
    )


@login_required
def get_chat_messages(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)

    # Only allow patrons and seekers to access chat
    if request.user.user_type not in ["patron", "seeker"]:
        return render(request, "partials/chat_messages.html", {"chat_messages": []})

    chat_messages = campaign.chat_messages.all().select_related("user")[:50]

    context = {"chat_messages": chat_messages, "user": request.user}
    return render(request, "partials/chat_messages.html", context)


@login_required
@require_POST
def create_donation(request, pk):
    """Handle donation creation via JSON (for chat interface)"""
    if request.user.user_type != "patron":
        return JsonResponse(
            {"success": False, "message": "Only patrons can donate."}, status=403
        )

    campaign = get_object_or_404(Campaign, pk=pk)

    try:
        data = json.loads(request.body)
        amount = data.get("amount")

        if not amount:
            return JsonResponse(
                {"success": False, "message": "Amount is required."}, status=400
            )

        amount = float(amount)
        if amount <= 0:
            return JsonResponse(
                {"success": False, "message": "Amount must be greater than 0."},
                status=400,
            )

        # Create the donation
        donation = Donation.objects.create(
            campaign=campaign, donor=request.user, amount=amount, status="pending"
        )

        return JsonResponse(
            {
                "success": True,
                "message": f"Donation of ${amount:.2f} submitted successfully! Pending admin approval.",
                "donation_id": donation.id,
                "donor_name": request.user.username,
            }
        )

    except ValueError:
        return JsonResponse(
            {"success": False, "message": "Invalid amount."}, status=400
        )
    except Exception:
        return JsonResponse(
            {"success": False, "message": "An error occurred."}, status=500
        )
