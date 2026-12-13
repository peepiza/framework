from django.views.generic import TemplateView
from rehearsal_planner.mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    page_title = "Главная"
