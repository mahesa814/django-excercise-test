import json
import re

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model

from .models import Campaign, ChatMessage, Donation

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.campaign_id = self.scope["url_route"]["kwargs"]["campaign_id"]
        self.room_group_name = f"chat_{self.campaign_id}"

        # Join room group
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)

        await self.accept()

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json["message"]

        # Check if user is authenticated and allowed to send messages
        user = self.scope["user"]
        if not user.is_authenticated:
            # Anonymous users cannot send messages
            return

        # Check for admin commands
        if user.user_type == "admin":
            command_result = await self.process_admin_command(user, message)
            if command_result:
                # Command was processed, broadcast the result
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        "type": "chat_message",
                        "message": command_result["message"],
                        "username": user.username,
                        "user_type": "admin",
                        "timestamp": command_result["timestamp"],
                    },
                )
                return

        if user.user_type not in ["patron", "seeker"]:
            # Only patrons and seekers can send regular messages
            return

        # Save message to database
        chat_message = await self.save_message(user, self.campaign_id, message)

        # Send message to room group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message,
                "username": user.username,
                "user_type": user.user_type,
                "timestamp": chat_message.created_at.strftime("%b %d, %Y %I:%M %p"),
            },
        )

    async def chat_message(self, event):
        # Send message to WebSocket
        await self.send(
            text_data=json.dumps(
                {
                    "message": event["message"],
                    "username": event["username"],
                    "user_type": event["user_type"],
                    "timestamp": event["timestamp"],
                }
            )
        )

    @database_sync_to_async
    def save_message(self, user, campaign_id, message):
        campaign = Campaign.objects.get(id=campaign_id)
        return ChatMessage.objects.create(campaign=campaign, user=user, message=message)

    @database_sync_to_async
    def process_admin_command(self, user, message):
        """Process admin commands like /accept <id> or /reject <id>"""
        # Check for /accept command
        accept_match = re.match(r"/accept\s+(\d+)", message.strip())
        if accept_match:
            donation_id = int(accept_match.group(1))
            return self._handle_accept_donation(user, donation_id)

        # Check for /reject command
        reject_match = re.match(r"/reject\s+(\d+)", message.strip())
        if reject_match:
            donation_id = int(reject_match.group(1))
            return self._handle_reject_donation(user, donation_id)

        return None

    def _handle_accept_donation(self, user, donation_id):
        """Accept a donation and update campaign amount"""
        try:
            donation = Donation.objects.select_related("donor", "campaign").get(
                id=donation_id, campaign_id=self.campaign_id
            )

            if donation.status == "confirmed":
                message = f"❌ Donation #{donation_id} is already confirmed."
            else:
                # Update donation status
                donation.status = "confirmed"
                donation.save()

                # Update campaign amount
                donation.campaign.amount_raised += donation.amount
                donation.campaign.save()

                # Create success message
                message = f"✅ Donation #{donation_id} from {donation.donor.username} for ${donation.amount} has been accepted!"

            # Save to database
            chat_message = ChatMessage.objects.create(
                campaign=donation.campaign, user=user, message=message
            )

            return {
                "message": message,
                "timestamp": chat_message.created_at.strftime("%b %d, %Y %I:%M %p"),
            }

        except Donation.DoesNotExist:
            message = f"❌ Donation #{donation_id} not found for this campaign."
            chat_message = ChatMessage.objects.create(
                campaign_id=self.campaign_id, user=user, message=message
            )
            return {
                "message": message,
                "timestamp": chat_message.created_at.strftime("%b %d, %Y %I:%M %p"),
            }

    def _handle_reject_donation(self, user, donation_id):
        """Reject a donation"""
        try:
            donation = Donation.objects.select_related("donor", "campaign").get(
                id=donation_id, campaign_id=self.campaign_id
            )

            campaign = donation.campaign

            if donation.status == "confirmed":
                message = f"❌ Cannot reject donation #{donation_id} - it's already confirmed."
            else:
                # Store info before deletion
                donor_name = donation.donor.username
                amount = donation.amount
                donation.delete()

                message = f"🚫 Donation #{donation_id} from {donor_name} for ${amount} has been rejected."

            # Save to database
            chat_message = ChatMessage.objects.create(
                campaign=campaign, user=user, message=message
            )

            return {
                "message": message,
                "timestamp": chat_message.created_at.strftime("%b %d, %Y %I:%M %p"),
            }

        except Donation.DoesNotExist:
            message = f"❌ Donation #{donation_id} not found for this campaign."
            chat_message = ChatMessage.objects.create(
                campaign_id=self.campaign_id, user=user, message=message
            )
            return {
                "message": message,
                "timestamp": chat_message.created_at.strftime("%b %d, %Y %I:%M %p"),
            }
