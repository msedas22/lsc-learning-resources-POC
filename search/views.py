from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.shortcuts import render

from wagtail.search.models import Query

from resources.models import ResourcePage


def search(request):
    search_query = request.GET.get("query", "").strip()
    page_number = request.GET.get("page", 1)

    if search_query:
        search_results = ResourcePage.objects.live().search(search_query)
        Query.get(search_query).add_hit()
    else:
        search_results = ResourcePage.objects.none()

    paginator = Paginator(search_results, 12)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "search/search.html",
        {
            "search_query": search_query,
            "search_results": page_obj,
        },
    )
