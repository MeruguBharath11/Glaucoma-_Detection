from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import FundusImage

@login_required
def upload_image(request):
    if request.method == 'POST':
        img = FundusImage.objects.create(
            image=request.FILES['image']
        )
        return redirect(f'/detect/?id={img.id}')

    return render(request, 'upload.html')
