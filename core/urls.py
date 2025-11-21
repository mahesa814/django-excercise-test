from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("campaigns/", views.campaign_list, name="campaign_list"),
    path("campaigns/new/", views.campaign_create, name="campaign_create"),
    path("campaigns/<int:pk>/", views.campaign_detail, name="campaign_detail"),
    path("campaigns/<int:pk>/edit/", views.campaign_edit, name="campaign_edit"),
    path("campaigns/<int:pk>/donate/", views.create_donation, name="create_donation"),
    path("campaigns/<int:pk>/post-comment/", views.post_comment, name="post_comment"),
    path("campaigns/<int:pk>/chat/", views.campaign_chat, name="campaign_chat"),
    path(
        "campaigns/<int:pk>/send-message/",
        views.send_chat_message,
        name="send_chat_message",
    ),
    path(
        "campaigns/<int:pk>/get-messages/",
        views.get_chat_messages,
        name="get_chat_messages",
    ),
    path("my-campaigns/", views.my_campaigns, name="my_campaigns"),
    path("my-donations/", views.my_donations, name="my_donations"),
    path("delete-donation/<int:pk>/", views.delete_donation, name="delete_donation"),
    path("delete-comment/<int:pk>/", views.delete_comment, name="delete_comment"),
    path("campaign-donations/", views.campaign_donations, name="campaign_donations"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("approve-campaign/<int:pk>/", views.approve_campaign, name="approve_campaign"),
    path("reject-campaign/<int:pk>/", views.reject_campaign, name="reject_campaign"),
    path(
        "change-campaign-status/<int:pk>/",
        views.change_campaign_status,
        name="change_campaign_status",
    ),
    path("confirm-donation/<int:pk>/", views.confirm_donation, name="confirm_donation"),
]
