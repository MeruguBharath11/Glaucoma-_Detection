from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.http import HttpResponse
import csv
from django.views.decorators.http import require_POST
from django.contrib import messages

# Attempt to import a results model; adjust if your project uses a different model
try:
    from glaucoma_detection.models import ScreeningResult
except Exception:
    ScreeningResult = None


def staff_required(user):
    return user.is_staff

@login_required
@user_passes_test(staff_required)
def admin_dashboard(request):
    users_count = User.objects.count()
    results_count = ScreeningResult.objects.count() if ScreeningResult else 0
    active_tab = request.GET.get('tab','results')
    context = {
        'users_count': users_count,
        'results_count': results_count,
        'active_tab': active_tab,
    }
    if active_tab == 'users':
        context['users'] = User.objects.all()
    else:
        if ScreeningResult:
            qs = ScreeningResult.objects.all().order_by('-created_at')[:200]
            # map results to a simple DTO for the template
            out = []
            for r in qs:
                out.append({
                    'prediction': getattr(r,'prediction',None),
                    'created_at': getattr(r,'created_at',None),
                    'image_url': getattr(r,'image_url',None) or getattr(r,'image',None)
                })
            context['results'] = out
        else:
            context['results'] = []
    return render(request, 'admin.html', context)


@login_required
@user_passes_test(staff_required)
def download_results_csv(request):
    """Return a CSV of available results. Adjust fields for your model."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="screening_results.csv"'
    writer = csv.writer(response)
    # Header
    writer.writerow(['id','prediction','created_at','image'])
    if ScreeningResult:
        for r in ScreeningResult.objects.all().order_by('-created_at'):
            writer.writerow([getattr(r,'id',None), getattr(r,'prediction',None), getattr(r,'created_at',None), getattr(r,'image_url',None) or getattr(r,'image',None)])
    return response


@login_required
@user_passes_test(staff_required)
def manage_users(request):
    users = User.objects.all().order_by('-is_staff','-is_superuser')
    return render(request, 'admin.html', {'active_tab':'users','users':users,'users_count':users.count()})


@login_required
@user_passes_test(staff_required)
def user_edit(request, uid):
    try:
        u = User.objects.get(pk=uid)
    except User.DoesNotExist:
        messages.error(request, 'User not found')
        return redirect('dashboard:admin_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        is_staff = True if request.POST.get('is_staff') == 'on' else False

        if not username:
            messages.error(request, 'Username is required')
            return redirect('dashboard:admin_dashboard')

        u.username = username
        u.email = email or ''
        u.is_staff = is_staff
        u.save()
        messages.success(request, 'User updated')
        return redirect('dashboard:admin_dashboard')

    return render(request, 'admin.html', {'active_tab': 'users', 'edit_user': u, 'users': User.objects.all(), 'users_count': User.objects.count()})


@login_required
@user_passes_test(staff_required)
@require_POST
def user_delete(request, uid):
    try:
        u = User.objects.get(pk=uid)
    except User.DoesNotExist:
        messages.error(request, 'User not found')
        return redirect('dashboard:admin_dashboard')

    if request.user == u:
        messages.error(request, 'You cannot delete yourself')
        return redirect('dashboard:admin_dashboard')
    if u.is_superuser:
        messages.error(request, 'Cannot delete superuser')
        return redirect('dashboard:admin_dashboard')

    u.delete()
    messages.success(request, 'User deleted')
    return redirect('dashboard:admin_dashboard')