from django.db import models

class FundusImage(models.Model):
    LABEL_CHOICES = [
        ('normal', 'Normal'),
        ('glaucoma', 'Glaucoma'),
        ('ungradable', 'Ungradable'),
    ]

    image = models.ImageField(upload_to='fundus/')
    label = models.CharField(
        max_length=20,
        choices=LABEL_CHOICES,
        blank=True,
        null=True
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.label or 'Pending'} - {self.uploaded_at}"
