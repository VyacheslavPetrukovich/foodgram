from django.shortcuts import redirect
from django.views.decorators.http import require_safe


@require_safe
def redirect_short_link(request, pk):
    return redirect(f'/recipes/{pk}/')
