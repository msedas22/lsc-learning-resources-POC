"""
Wrapped version of Wagtail's document serve view. Records a DOWNLOAD event
before delegating to the original view.

Hooked up in lsc_resources/urls.py — registered before the default
wagtaildocs URL include so it wins routing.

Note: only PDF/Document downloads are tracked through a Django view.
Images and uploaded videos (wagtailmedia) are served as direct file URLs
from storage, so we use ResourcePage views as a proxy for their consumption.
"""

import logging

from django.shortcuts import get_object_or_404

from .models import MediaEvent
from .services import record_event

logger = logging.getLogger(__name__)


def serve_document(request, document_id, document_filename):
    from wagtail.documents import get_document_model
    from wagtail.documents.views.serve import serve as wagtail_serve_document

    Document = get_document_model()
    doc = get_object_or_404(Document, id=document_id)
    record_event(MediaEvent.DOWNLOAD, doc, request=request, label=doc.title or doc.filename)
    return wagtail_serve_document(request, document_id, document_filename)
