import os

from django.core.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_IMAGE_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


def validate_image_file(file_obj):
    """Validate uploaded image extension and size (max 2 MB)."""
    if not file_obj:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f'Unsupported file type "{ext}". Allowed formats: JPG, JPEG, PNG, WEBP.'
        )
    if file_obj.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError('Image file size must be 2 MB or less.')
