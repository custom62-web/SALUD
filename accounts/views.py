from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Membership


def residence_required(view):
    @login_required
    @wraps(view)
    def wrapped(request: HttpRequest, *args, **kwargs):
        memberships = Membership.objects.filter(
            user=request.user,
            is_active=True,
            residence__is_active=True,
        ).select_related('residence')
        residence_id = request.session.get('active_residence_id')
        membership = memberships.filter(residence_id=residence_id).first() if residence_id else None
        if membership is None:
            if memberships.count() == 1:
                membership = memberships.first()
                request.session['active_residence_id'] = membership.residence_id
            elif memberships.exists():
                return redirect('choose_residence')
            else:
                return render(request, 'accounts/no_membership.html', status=403)
        request.active_membership = membership
        request.active_residence = membership.residence
        return view(request, *args, **kwargs)

    return wrapped


@login_required
def choose_residence(request):
    memberships = Membership.objects.filter(
        user=request.user,
        is_active=True,
        residence__is_active=True,
    ).select_related('residence')
    if request.method == 'POST':
        membership = get_object_or_404(memberships, pk=request.POST.get('membership'))
        request.session['active_residence_id'] = membership.residence_id
        return redirect('dashboard')
    return render(request, 'accounts/choose_residence.html', {'memberships': memberships})

# Create your views here.
