class DataMixin:
    page_title = ""
    paginate_by = 5

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context.update(page_title=self.page_title, params=params.urlencode(), page=context.get("page_obj"))
        return context
