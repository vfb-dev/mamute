import json
import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from svix.webhooks import Webhook, WebhookVerificationError

from .models import UserProfile


logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def clerk_webhook(request):
    if not settings.CLERK_WEBHOOK_SECRET:
        logger.error("CLERK_WEBHOOK_SECRET is missing")
        return HttpResponse(status=503)

    verifier = Webhook(settings.CLERK_WEBHOOK_SECRET)
    payload = request.body
    try:
        verifier.verify(payload, request.headers)
        event = json.loads(payload)
    except WebhookVerificationError:
        return HttpResponse("Invalid webhook signature", status=400)
    except ValueError:
        return HttpResponse("Invalid webhook JSON", status=400)

    if not isinstance(event, dict) or not isinstance(event.get("type"), str):
        return HttpResponse("Invalid webhook event", status=400)
    if event["type"] != "user.created":
        return HttpResponse(status=204)

    data = event.get("data")
    clerk_id = data.get("id") if isinstance(data, dict) else None
    user_model = get_user_model()
    max_id_length = user_model._meta.get_field("username").max_length
    if not isinstance(clerk_id, str) or not clerk_id or len(clerk_id) > max_id_length:
        return HttpResponse("Invalid Clerk user ID", status=400)
    if UserProfile.objects.filter(clerk_id=clerk_id).exists():
        return HttpResponse(status=204)

    first_name = data.get("first_name") or ""
    last_name = data.get("last_name") or ""
    name = f"{first_name} {last_name}".strip() or data.get("username") or clerk_id
    primary_email_id = data.get("primary_email_address_id")
    email = next(
        (
            address["email_address"]
            for address in data.get("email_addresses", [])
            if primary_email_id and address["id"] == primary_email_id
        ),
        "",
    )

    try:
        with transaction.atomic():
            user = user_model.objects.create_user(
                username=clerk_id,
                email=email,
                first_name=first_name[:user_model._meta.get_field("first_name").max_length],
                last_name=last_name[:user_model._meta.get_field("last_name").max_length],
            )
            UserProfile.objects.create(
                user=user,
                clerk_id=clerk_id,
                name=name[:UserProfile._meta.get_field("name").max_length],
                image=data.get("image_url") or None,
            )
    except IntegrityError:
        # A concurrent delivery may have created the profile since the first lookup.
        if not UserProfile.objects.filter(clerk_id=clerk_id).exists():
            raise

    return HttpResponse(status=204)
