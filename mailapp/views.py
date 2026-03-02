import json
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout

from .html_builder import build_full_html
from .shopify_api import (
    shopify_sku_search,
    shopify_title_search,
    shopify_tag_search,
    shopify_ranking_search,
    env_status,
)


@login_required
def index(request):
    return render(request, 'mailapp/index.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
@require_POST
def api_generate(request):
    try:
        body = json.loads(request.body)
        blocks = body.get('blocks', [])
        html_out = build_full_html(blocks)
        return JsonResponse({'html': html_out})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_POST
def api_search_sku(request):
    try:
        body = json.loads(request.body)
        query = body.get('query', '').strip()
        hits = int(body.get('hits', 12))
        if len(query) < 1:
            return JsonResponse({'results': []})
        results = shopify_sku_search(query, hits=hits)
        return JsonResponse({'results': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_POST
def api_search_title(request):
    try:
        body = json.loads(request.body)
        query = body.get('query', '').strip()
        hits = int(body.get('hits', 12))
        if len(query) < 2:
            return JsonResponse({'results': []})
        results = shopify_title_search(query, hits=hits)
        return JsonResponse({'results': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_POST
def api_search_tag(request):
    try:
        body = json.loads(request.body)
        query = body.get('query', '').strip()
        hits = int(body.get('hits', 12))
        if len(query) < 1:
            return JsonResponse({'results': []})
        results = shopify_tag_search(query, hits=hits)
        return JsonResponse({'results': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_GET
def api_search_ranking(request):
    try:
        hits = int(request.GET.get('hits', 20))
        results = shopify_ranking_search(hits=hits)
        return JsonResponse({'results': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@require_GET
def api_env_status(request):
    return JsonResponse({'status': env_status()})
