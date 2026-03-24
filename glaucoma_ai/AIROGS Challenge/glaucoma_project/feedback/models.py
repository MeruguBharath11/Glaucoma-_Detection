from django.db import models
from glaucoma_detection.models import ScreeningResult
from django.contrib.auth.models import User

class Feedback(models.Model):
    result = models.ForeignKey(ScreeningResult, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.TextField()
    expert_label = models.CharField(max_length=20)
