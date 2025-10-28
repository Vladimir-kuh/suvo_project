// Используем глобальный jQuery, который мы подключили через CDN
if (window.jQuery) {
    (function($) {
        $(document).ready(function() {
            // Инициализация Select2 для всех select с классом 'select2-admin'
            $('.select2-admin').select2({
                width: 'resolve' // автоматически подбирает ширину
            });
        });
    })(window.jQuery);
}