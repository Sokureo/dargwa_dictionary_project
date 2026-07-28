from django import forms
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class MediaFileUploadWidget(forms.TextInput):
    """Текстовое поле с кнопкой-иконкой для загрузки файла (звук/изображение)."""

    template_name = 'widgets/media_upload_widget.html'

    def __init__(self, *args, media_kind, upload_url_name, accept='', **kwargs):
        self.media_kind = media_kind
        self.upload_url_name = upload_url_name
        self.accept = accept
        super().__init__(*args, **kwargs)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context['widget']['media_kind'] = self.media_kind
        context['widget']['accept'] = self.accept
        context['widget']['upload_url'] = reverse(self.upload_url_name)
        context['widget']['upload_title'] = (
            _('Загрузить аудиофайл') if self.media_kind == 'sound' else _('Загрузить изображение')
        )
        return context

    class Media:
        css = {
            'all': ('css/media_upload_widget.css',)
        }
        js = ('js/media_upload_widget.js',)


class CheckboxSelectMultipleWithSelectAll(forms.CheckboxSelectMultiple):
    template_name = 'widgets/checkbox_widget.html'

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)

        total_count = self.choices.queryset.count() if hasattr(self.choices, 'queryset') else len(self.choices)
        selected_count = len(value if value else [])

        context['widget']['all_selected'] = 0 < total_count == selected_count
        context['widget']['select_all_text'] = _("Выбрать всё")
        context['widget']['placeholder_text'] = _("Все")

        return context

    class Media:
        css = {
            'all': ('css/checkbox_widget.css',)
        }
        js = ('js/checkbox_widget.js',)
