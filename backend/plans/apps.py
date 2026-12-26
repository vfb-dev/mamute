from django.apps import AppConfig
from django.conf import settings
from django.core.checks import Error, register
from django.core.exceptions import ValidationError
from django.core.validators import validate_domain_name


class PlansConfig(AppConfig):
    name = 'plans'


@register(deploy=True)
def check_production(app_configs, **kwargs):
    """Fail before migrations when sign-up or interviews would be unavailable."""
    errors = []
    host = settings.ALLOWED_HOSTS[0] if settings.ALLOWED_HOSTS else ''
    try:
        validate_domain_name(host)
    except ValidationError:
        errors.append(Error('Set MAMUTE_DOMAIN to a bare DNS hostname.', id='plans.E001'))
    if settings.ALLOWED_HOSTS != [host] or settings.VOICE_ORIGINS != [f'https://{host}']:
        errors.append(Error('Use the same HTTPS hostname for voice and the site.', id='plans.E002'))
    issuer = settings.CLERK_ISSUER.removeprefix('https://')
    try:
        validate_domain_name(issuer)
        if issuer == settings.CLERK_ISSUER or issuer.endswith('.accounts.dev'):
            raise ValidationError('Expected a production issuer.')
    except ValidationError:
        errors.append(Error('Set the production CLERK_ISSUER URL.', id='plans.E003'))
    if not settings.CLERK_WEBHOOK_SECRET.startswith('whsec_') or len(settings.CLERK_WEBHOOK_SECRET) <= 6:
        errors.append(Error('Set the production CLERK_WEBHOOK_SECRET.', id='plans.E004'))
    keys = {'gemini': settings.GEMINI_API_KEY, 'openai': settings.OPENAI_API_KEY}
    if not keys.get(settings.AI_PROVIDER):
        errors.append(Error('Set AI_PROVIDER and its matching API key.', id='plans.E005'))
    return errors
