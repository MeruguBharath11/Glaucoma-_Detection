from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.models import User
from django.urls import reverse

from .utils import predict_glaucoma
from .models import DetectionResult
from data_acquisition.models import FundusImage


# =========================
# USER / DOCTOR FLOW
# =========================

@login_required
def detect_glaucoma(request):
    if request.method == "POST":
        image = request.FILES.get("image")

        if not image:
            return render(request, "upload.html", {
                "error": "No image uploaded"
            })

        # Patient information
        patient_id = request.POST.get("patient_id", "").strip()
        patient_name = request.POST.get("patient_name", "").strip()
        patient_age = request.POST.get("patient_age", "").strip()
        eye_side = request.POST.get("eye_side", "").strip()  # Left / Right

        if not patient_id or not patient_name:
            return render(request, "upload.html", {
                "error": "Patient ID and Patient Name are required"
            })

        try:
            patient_age = int(patient_age) if patient_age else None
        except ValueError:
            return render(request, "upload.html", {
                "error": "Patient age must be a valid number"
            })

        # Save image
        fs = FileSystemStorage()
        filename = fs.save(image.name, image)
        image_path = fs.path(filename)

        # Run prediction
        try:
            prediction, confidence, probability = predict_glaucoma(image_path)
        except Exception as e:
            return render(request, "upload.html", {
                "error": f"Model error: {str(e)}"
            })

        # Save result
        DetectionResult.objects.create(
            user=request.user,
            image=filename,
            prediction=prediction,
            confidence=confidence,
            probability=probability,
            eye_side=eye_side or None,
            patient_id=patient_id,
            patient_name=patient_name,
            patient_age=patient_age
        )

        return redirect("results")

    # If image is selected from dataset
    fid = request.GET.get("id")
    if fid:
        try:
            fi = FundusImage.objects.get(id=fid)

            try:
                prediction, confidence, probability = predict_glaucoma(fi.image.path)
            except Exception as e:
                return render(request, "upload.html", {
                    "error": f"Model error: {str(e)}"
                })

            DetectionResult.objects.create(
                user=request.user,
                image=fi.image.name,
                prediction=prediction,
                confidence=confidence,
                probability=probability
            )

            return redirect("results")

        except FundusImage.DoesNotExist:
            return render(request, "upload.html", {
                "error": "Selected image not found"
            })

    return render(request, "upload.html")


@login_required
def dashboard(request):
    results = DetectionResult.objects.filter(
        user=request.user
    ).order_by("-created_at")

    total_scans = results.count()
    glaucoma_cases = results.filter(prediction="Glaucoma").count()
    normal_cases = results.filter(prediction="Normal").count()

    detection_rate = 0
    if total_scans > 0:
        detection_rate = round((glaucoma_cases / total_scans) * 100, 1)

    return render(request, "doctor_dashboard.html", {
        "results": results,
        "total_scans": total_scans,
        "glaucoma_cases": glaucoma_cases,
        "normal_cases": normal_cases,
        "detection_rate": detection_rate
    })


@login_required
def upload_image(request):
    return render(request, "upload.html")


@login_required
def results(request):
    latest = DetectionResult.objects.filter(
        user=request.user
    ).order_by("-created_at").first()

    if not latest:
        return render(request, "results.html", {
            "no_results": True
        })

    return render(request, "results.html", {
        "result_id": latest.id,
        "image": latest.image.url,
        "prediction": latest.prediction,
        "confidence": latest.confidence,
        "raw_prob": latest.probability,
        "patient_id": latest.patient_id,
        "patient_name": latest.patient_name,
        "patient_age": latest.patient_age,
        "eye_side": latest.eye_side,
        "created_at": latest.created_at,
        "pdf": f"{reverse('report')}?case={latest.id}"
    })


# =========================
# ADMIN FLOW
# =========================

def is_admin(user):
    return user.is_staff or user.is_superuser


@user_passes_test(is_admin)
def admin_dashboard(request):
    users = User.objects.all().order_by("-date_joined")
    results = DetectionResult.objects.select_related("user").order_by("-created_at")

    total_users = users.count()
    total_predictions = results.count()
    glaucoma_cases = results.filter(prediction="Glaucoma").count()

    feedbacks = []
    try:
        from feedback.models import Feedback
        feedbacks = Feedback.objects.select_related("user")
    except Exception:
        pass

    return render(request, "admin.html", {
        "users": users,
        "results": results,
        "feedbacks": feedbacks,
        "total_users": total_users,
        "total_predictions": total_predictions,
        "glaucoma_cases": glaucoma_cases,
    })


@user_passes_test(is_admin)
def deactivate_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = False
    user.save()
    return redirect("admin_dashboard")


@user_passes_test(is_admin)
def activate_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = True
    user.save()
    return redirect("admin_dashboard")


@user_passes_test(is_admin)
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user != request.user:
        user.delete()
    return redirect("admin_dashboard")
