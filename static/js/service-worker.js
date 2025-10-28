// static/js/service-worker.js

console.log('Service Worker Loaded');

self.addEventListener('push', function(event) {
    console.log('[Service Worker] Push Received.');
    
    // Данные приходят в формате JSON
    const data = event.data.json();
    
    const title = data.title || 'Новое уведомление';
    const options = {
        body: data.body || 'Вам пришло новое уведомление.',
        icon: data.icon || '/static/images/icon.png', // Убедитесь, что иконка существует
        badge: data.badge || '/static/images/badge.png', // Иконка для мобильных устройств
        data: {
            url: data.url || '/'
        }
    };

    event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener('notificationclick', function(event) {
    console.log('[Service Worker] Notification click Received.');

    event.notification.close();

    const urlToOpen = event.notification.data.url;
    
    event.waitUntil(
        clients.matchAll({
            type: 'window'
        }).then(function(clientList) {
            for (let i = 0; i < clientList.length; i++) {
                const client = clientList[i];
                if (client.url === urlToOpen && 'focus' in client) {
                    return client.focus();
                }
            }
            if (clients.openWindow) {
                return clients.openWindow(urlToOpen);
            }
        })
    );
});