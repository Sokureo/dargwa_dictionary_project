import json
import os

from django import forms
from django.conf import settings
from django.conf.urls import url
from django.contrib import admin, messages
from django.core.files.storage import default_storage
from django.db import models
from django.http import HttpResponseRedirect, JsonResponse
from django.urls import reverse
from django.utils.text import get_valid_filename
from django.utils.translation import gettext_lazy as _

from .views_admin import (
    DeleteDictionaryView,
    ExportDictionaryView,
    ImportDictionaryView,
)
from .models import (
    Word,
    Idiom,
    PartOfSpeech,
    SyntacticClass,
    Gender,
    Grammems,
    CaseFrame,
    Structure,
    Source,
    Irregularities,
    Origin,
    Polysemy,
    Link,
    WordForm,
    Morpheme,
    MorphemeType,
    MorphemeNumber,
    ContactMessage,
)
from .scripts import make_gender_words
from .widgets import MediaFileUploadWidget


admin.site.site_header = 'Лексикографическая база даргинских идиомов'

with open(settings.BASE_DIR / 'config.json', encoding='utf-8') as _config_file:
    _CONFIG = json.load(_config_file)

SOUND_EXTENSIONS = set(_CONFIG['SOUND_EXTENSIONS'])
IMAGE_EXTENSIONS = set(_CONFIG['IMAGE_EXTENSIONS'])


@admin.register(Link)
class LinkAdmin(admin.ModelAdmin):
    search_fields = (
        'word__link_cyr',
        'word__entry_cyr',
        'link_word__link_cyr',
        'link_word__entry_cyr',
    )


class WordInline(admin.TabularInline):
    extra = 1
    formfield_overrides = {
        models.CharField: {'widget': forms.TextInput(attrs={'rows': 1, 'cols': 60})},
    }


class MorphemeInline(WordInline):
    model = Morpheme


class WordFormsInline(WordInline):
    model = WordForm


@admin.register(Word)
class WordAdmin(admin.ModelAdmin):
    list_display = (
        'entry_cyr',
        'entry_lat',
        'pos',
        'idiom',
        'meaning_rus',
        'meaning_eng',
        'gloss',
    )
    search_fields = (
        'entry_cyr',
        'entry_lat',
        'meaning_rus',
        'meaning_eng',
        'gloss',
    )
    list_filter = (
        'pos',
        'idiom',
    )
    inlines = (
        MorphemeInline,
        WordFormsInline,
    )
    list_max_show_all = 1000
    change_list_template = 'admin/word/change_list.html'

    def save_model(self, request, obj, form, change):
        obj.class_words_cyr, obj.class_words_lat = make_gender_words(
            obj.entry_cyr,
            obj.entry_lat,
        )
        super(WordAdmin, self).save_model(request, obj, form, change)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'sound':
            kwargs['widget'] = MediaFileUploadWidget(
                media_kind='sound',
                upload_url_name='admin:upload_sound',
                accept=','.join(sorted(SOUND_EXTENSIONS)),
            )
        elif db_field.name == 'img':
            kwargs['widget'] = MediaFileUploadWidget(
                media_kind='image',
                upload_url_name='admin:upload_image',
                accept=','.join(sorted(IMAGE_EXTENSIONS)),
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def upload_sound(self, request):
        if not self.has_change_permission(request):
            return JsonResponse({'error': 'Нет прав доступа'}, status=403)

        uploaded_file = request.FILES.get('file')
        if request.method != 'POST' or not uploaded_file:
            return JsonResponse({'error': 'Файл не передан'}, status=400)

        if not self._has_allowed_extension(uploaded_file.name, SOUND_EXTENSIONS):
            return JsonResponse(
                {'error': f'Недопустимый формат файла. Разрешены: {", ".join(sorted(SOUND_EXTENSIONS))}'},
                status=400,
            )

        idiom = Idiom.objects.filter(pk=request.POST.get('idiom_id')).first()
        pos = PartOfSpeech.objects.filter(pk=request.POST.get('pos_id')).first()
        if not idiom or not pos:
            return JsonResponse(
                {'error': 'Сначала выберите язык/диалект и часть речи'},
                status=400,
            )

        filename = self._fit_filename(uploaded_file.name, 'sound')
        target_path = f'sound/{idiom}/{pos}/{filename}'
        if default_storage.exists(target_path):
            return JsonResponse({
                'filename': os.path.basename(target_path),
                'message': 'Файл с таким названием уже существует.',
            })
        saved_path = default_storage.save(target_path, uploaded_file)
        return JsonResponse({'filename': os.path.basename(saved_path)})

    def upload_image(self, request):
        if not self.has_change_permission(request):
            return JsonResponse({'error': 'Нет прав доступа'}, status=403)

        uploaded_file = request.FILES.get('file')
        if request.method != 'POST' or not uploaded_file:
            return JsonResponse({'error': 'Файл не передан'}, status=400)

        if not self._has_allowed_extension(uploaded_file.name, IMAGE_EXTENSIONS):
            return JsonResponse(
                {'error': f'Недопустимый формат файла. Разрешены: {", ".join(sorted(IMAGE_EXTENSIONS))}'},
                status=400,
            )

        filename = self._fit_filename(uploaded_file.name, 'img')
        target_path = f'image/{filename}'
        if default_storage.exists(target_path):
            return JsonResponse({
                'filename': os.path.basename(target_path),
                'message': 'Файл с таким названием уже существует.',
            })
        saved_path = default_storage.save(target_path, uploaded_file)
        return JsonResponse({'filename': os.path.basename(saved_path)})

    def _has_allowed_extension(self, filename, allowed_extensions):
        ext = os.path.splitext(filename)[1].lower()
        return ext in allowed_extensions

    def _fit_filename(self, original_name, field_name, storage_suffix_room=12):
        """Приводит имя файла к валидному виду и обрезает его так, чтобы
        оно (вместе с расширением) гарантированно поместилось в поле БД,
        оставляя запас на суффикс, который storage добавляет при совпадении имён.
        """
        filename = get_valid_filename(original_name)
        max_length = Word._meta.get_field(field_name).max_length
        name, ext = os.path.splitext(filename)
        limit = max(max_length - storage_suffix_room - len(ext), 1)
        return name[:limit] + ext

    def update_links(self, request):
        words = Word.objects.filter(link_cyr__isnull=False)
        for word in words:
            link_word = Word.objects.filter(
                entry_cyr=word.link_cyr,
                idiom=word.idiom,
            ).exclude(id=word.id).first()
            if link_word and not Link.objects.filter(word=word, link_word=link_word).exists():
                Link.objects.create(word=word, link_word=link_word)
        messages.success(request, 'Ссылки обновлены')
        return HttpResponseRedirect(reverse('admin:dictionary_word_changelist'))

    def get_urls(self):
        urls = super(WordAdmin, self).get_urls()
        my_urls = [
            url(
                r'^update_links/$',
                self.admin_site.admin_view(self.update_links),
                name='update_links',
                ),
            url(r'^import/$',
                self.admin_site.admin_view(ImportDictionaryView.as_view()),
                name='import_dict',
                ),
            url(r'^delete/$',
                self.admin_site.admin_view(DeleteDictionaryView.as_view()),
                name='delete_dict',
                ),
            url(r'^export/$',
                self.admin_site.admin_view(ExportDictionaryView.as_view()),
                name='export_dict',
                ),
            url(r'^upload_sound/$',
                self.admin_site.admin_view(self.upload_sound),
                name='upload_sound',
                ),
            url(r'^upload_image/$',
                self.admin_site.admin_view(self.upload_image),
                name='upload_image',
                ),
        ]
        return my_urls + urls


@admin.register(Idiom)
class IdiomAdmin(admin.ModelAdmin):
    pass


@admin.register(PartOfSpeech)
class PartOfSpeechAdmin(admin.ModelAdmin):
    pass


@admin.register(SyntacticClass)
class SyntacticClassAdmin(admin.ModelAdmin):
    pass


@admin.register(Gender)
class GenderAdmin(admin.ModelAdmin):
    pass


@admin.register(Grammems)
class GrammemsAdmin(admin.ModelAdmin):
    pass


@admin.register(CaseFrame)
class CaseFrameAdmin(admin.ModelAdmin):
    pass


@admin.register(Structure)
class StructureAdmin(admin.ModelAdmin):
    pass


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    pass


@admin.register(Irregularities)
class IrregularitiesAdmin(admin.ModelAdmin):
    pass


@admin.register(Origin)
class OriginAdmin(admin.ModelAdmin):
    pass


@admin.register(Polysemy)
class PolysemyAdmin(admin.ModelAdmin):
    pass


@admin.register(Morpheme)
class MorphemeAdmin(admin.ModelAdmin):
    search_fields = (
        'morpheme',
        'morph_number__morph_number',
    )
    list_display = (
        'morpheme',
        'order_id',
        'morph_type',
        'morph_number',
        'word',
    )
    list_filter = (
        'morph_type',
        'order_id',
    )


@admin.register(WordForm)
class WordFormAdmin(admin.ModelAdmin):
    pass


@admin.register(MorphemeType)
class MorphemeTypeAdmin(admin.ModelAdmin):
    search_fields = (
        'morph_type',
    )


@admin.register(MorphemeNumber)
class MorphemeNumberAdmin(admin.ModelAdmin):
    search_fields = (
        'morph_number',
    )


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'email', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('email', 'subject', 'message')
    list_editable = ('is_read',)
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        return super().get_queryset(request).order_by('-created_at')

    actions = ['mark_as_read', 'mark_as_unread']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f'{queryset.count()} сообщений отмечено как прочитанные.')

    mark_as_read.short_description = _('Отметить как прочитанные')

    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, f'{queryset.count()} сообщений отмечено как непрочитанные.')

    mark_as_unread.short_description = _('Отметить как непрочитанные')
