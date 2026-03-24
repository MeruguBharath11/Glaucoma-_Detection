from django.db import models
from django.contrib.auth.models import User


class DetectionResult(models.Model):

    EYE_CHOICES = (
        ('Left', 'Left'),
        ('Right', 'Right'),
    )

    # Doctor / User
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='detection_results'
    )

    # Uploaded image
    image = models.ImageField(upload_to='detections/')

    # Prediction details
    prediction = models.CharField(max_length=50)  # Normal / Glaucoma
    confidence = models.FloatField()               # e.g. 92.5
    probability = models.FloatField()              # raw probability

    # Eye side
    eye_side = models.CharField(
        max_length=5,
        choices=EYE_CHOICES,
        blank=True,
        null=True
    )

    # Patient Information
    patient_id = models.CharField(max_length=50, blank=True, null=True)
    patient_name = models.CharField(max_length=150, blank=True, null=True)
    patient_age = models.IntegerField(blank=True, null=True)

    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        patient_info = f" - {self.patient_name}" if self.patient_name else ""
        return f"{self.user.username}{patient_info} - {self.prediction}"
