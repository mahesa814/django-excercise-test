from django.test import TestCase, Client
from django.urls import reverse
from .models import CustomUser, Campaign, Donation
from decimal import Decimal

class ModelTests(TestCase):

    def test_create_custom_user(self):
        user = CustomUser.objects.create_user(username='testuser', password='password', user_type='seeker')
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.user_type, 'seeker')

    def test_create_campaign(self):
        seeker = CustomUser.objects.create_user(username='seeker', password='password', user_type='seeker')
        campaign = Campaign.objects.create(
            title='Test Campaign',
            description='A test campaign.',
            funding_goal=Decimal('1000.00'),
            seeker=seeker
        )
        self.assertEqual(campaign.title, 'Test Campaign')
        self.assertEqual(campaign.seeker, seeker)

    def test_create_donation(self):
        seeker = CustomUser.objects.create_user(username='seeker', password='password', user_type='seeker')
        patron = CustomUser.objects.create_user(username='patron', password='password', user_type='patron')
        campaign = Campaign.objects.create(
            title='Test Campaign',
            description='A test campaign.',
            funding_goal=Decimal('1000.00'),
            seeker=seeker
        )
        donation = Donation.objects.create(
            campaign=campaign,
            donor=patron,
            amount=Decimal('50.00')
        )
        self.assertEqual(donation.amount, Decimal('50.00'))
        self.assertEqual(donation.campaign, campaign)
        self.assertEqual(donation.donor, patron)

class ViewTests(TestCase):

    def setUp(self):
        self.client = Client()
        self.seeker = CustomUser.objects.create_user(username='seeker', password='password', user_type='seeker')
        self.campaign = Campaign.objects.create(
            title='Test Campaign',
            description='A test campaign.',
            funding_goal=Decimal('1000.00'),
            seeker=self.seeker,
            status='active'
        )

    def test_home_view(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Campaign')

    def test_campaign_list_view(self):
        response = self.client.get(reverse('campaign_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Campaign')

    def test_campaign_detail_view(self):
        response = self.client.get(reverse('campaign_detail', args=[self.campaign.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Campaign')

