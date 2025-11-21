from django.contrib import admin
from .models import CustomUser, Campaign, Donation

admin.site.register(CustomUser)
admin.site.register(Campaign)
admin.site.register(Donation)

