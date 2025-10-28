from django.contrib import admin
from .models import NotificationTemplate, NotificationRule, NotificationLog

from django import forms

class NotificationTemplateAdminForm(forms.ModelForm):
    class Meta:
        model = NotificationTemplate
        fields = '__all__'
        widgets = {
            'channel': forms.Select(attrs={'class': 'select2-admin'}),
        }
        help_texts = {
            'body': """
                <b>Доступные переменные:</b><br>
                <b>Для заявки (ServiceRequest):</b><br>
                <ul>
                    <li>{{ request.id }} - ID заявки</li>
                    <li>{{ request.service_name }} - Название услуги</li>
                    <li>{{ request.get_status_display }} - Статус заявки</li>
                    <li>{{ request.applicant_name }} - ФИО заявителя</li>
                    <li>{{ request.applicant_phone }} - Телефон заявителя</li>
                    <li>{{ request.service_address }} - Адрес выезда</li>
                    <li>{{ request.start_time|date:"d.m.Y H:i" }} - Дата и время выезда</li>
                    <li>{{ request.assigned_employee.fio }} - ФИО исполнителя</li>
                    <li>{{ request.department.name }} - Название отдела</li>
                </ul>
                <b>Для комментария (ServiceRequestComment):</b><br>
                <ul>
                    <li>{{ comment.author.fio }} - Автор комментария</li>
                    <li>{{ comment.text }} - Текст комментария</li>
                </ul>
                <br>
                <i>Примечание: доступность переменных зависит от триггера.</i>
            """
        }

@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    form = NotificationTemplateAdminForm
    list_display = ('name', 'channel', 'subject')

    class Media:
        css = {
            'all': ('https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/css/select2.min.css',)
        }
        js = ('https://code.jquery.com/jquery-3.6.0.min.js',
              'https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/js/select2.min.js',
              '/static/js/admin_custom.js')
    list_filter = ('channel',)
    search_fields = ('name', 'subject', 'body')

class NotificationRuleAdminForm(forms.ModelForm):
    class Meta:
        model = NotificationRule
        fields = '__all__'
        widgets = {
            'trigger_event': forms.Select(attrs={'class': 'select2-admin'}),
            'recipient_type': forms.Select(attrs={'class': 'select2-admin'}),
        }

@admin.register(NotificationRule)
class NotificationRuleAdmin(admin.ModelAdmin):
    form = NotificationRuleAdminForm
    list_display = ('name', 'trigger_event', 'recipient_type', 'template', 'is_active', 'channel')
    list_filter = ('is_active', 'trigger_event', 'recipient_type', 'template__channel')
    search_fields = ('name',)
    
    # Упрощенное отображение для ForeignKey
    raw_id_fields = ('recipient_user', 'recipient_group', 'template')

    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'is_active', 'trigger_event')
        }),
        ('Условия и Получатели', {
            'fields': ('conditions', 'recipient_type', 'recipient_user', 'recipient_group'),
            'description': """
                <div style="margin-top: 10px; padding: 10px; border: 1px solid #ccc; border-radius: 4px; background-color: #f9f9f9;">
                    <h4>Справка по заполнению поля "Условия (Фильтры)"</h4>
                    <p>Поле "Условия" использует JSON-формат для фильтрации событий. Логика аналогична Django ORM, где ключи — это пути к полям, а значения — ожидаемые значения.</p>
                    <p><strong>Базовый синтаксис:</strong> <code>{"field__lookup": "value"}</code></p>
                    
                    <h5>Пример 1: Заявка выполнена или отменена</h5>
                    <p>Отправить уведомление, если статус заявки изменился на "Выполнено" или "Отменено".</p>
                    <pre><code>{
  "status__in": ["DONE", "CANCELLED"]
}</code></pre>
                    <p><em>(Используется с триггером "Статус заявки изменен")</em></p>

                    <h5>Пример 2: Новый комментарий для VIP-клиента</h5>
                    <p>Среагировать на новый публичный комментарий к заявке с тегом "VIP-клиент".</p>
                    <pre><code>{
  "comment__is_public": true,
  "request__tags__contains": "VIP-клиент"
}</code></pre>
                    <p><em>(Используется с триггером "Добавлен комментарий". Предполагается, что у модели заявки есть поле <code>tags</code>)</em></p>

                    <h5>Пример 3: Назначен конкретный исполнитель</h5>
                    <p>Отправить уведомление, если на заявку назначен исполнитель с определенным ID.</p>
                    <pre><code>{
  "employee__id": 123
}</code></pre>
                    <p><em>(Используется с триггером "Назначен исполнитель")</em></p>
                </div>
            """
        }),
        ('Действие', {
            'fields': ('template', 'delay_minutes')
        }),
    )

    def channel(self, obj):
        return obj.template.get_channel_display()
    channel.short_description = 'Канал'

    class Media:
        css = {
            'all': ('https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/css/select2.min.css',)
        }
        js = ('https://code.jquery.com/jquery-3.6.0.min.js',
              'https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/js/select2.min.js',
              '/static/js/admin_custom.js')


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'rule', 'channel', 'status', 'recipient_preview', 'sent_at')
    list_filter = ('status', 'channel', 'created_at')
    search_fields = ('recipient_details', 'error_message')
    readonly_fields = ('created_at', 'sent_at', 'rule', 'trigger_object', 'recipient_details', 'channel', 'status', 'error_message')

    def recipient_preview(self, obj):
        return obj.recipient_details.get('email') or obj.recipient_details.get('user_id') or 'N/A'
    recipient_preview.short_description = 'Получатель'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
