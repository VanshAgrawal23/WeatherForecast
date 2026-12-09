/*
 * SkyCast Weather Forecasting - Background Service Worker
 * Handles Web Push notifications and notification clicks even when the website is closed.
 */

self.addEventListener('install', function(event) {
    self.skipWaiting();
});

self.addEventListener('activate', function(event) {
    event.waitUntil(self.clients.claim());
});

self.addEventListener('push', function(event) {
    let payload = {
        title: 'SkyCast Weather Alert',
        body: 'Significant weather conditions reported for your location.',
        icon: 'https://cdn-icons-png.flaticon.com/512/1163/1163657.png',
        badge: 'https://cdn-icons-png.flaticon.com/512/1163/1163657.png',
        tag: 'weather-alert',
        url: '/Weather/'
    };

    if (event.data) {
        try {
            const json = event.data.json();
            payload = Object.assign(payload, json);
        } catch (e) {
            payload.body = event.data.text();
        }
    }

    const options = {
        body: payload.body,
        icon: payload.icon || 'https://cdn-icons-png.flaticon.com/512/1163/1163657.png',
        badge: payload.badge || 'https://cdn-icons-png.flaticon.com/512/1163/1163657.png',
        tag: payload.tag || 'skycast-weather-notification',
        renotify: true,
        vibrate: [200, 100, 200],
        data: {
            url: payload.url || '/Weather/',
            timestamp: Date.now()
        },
        actions: [
            { action: 'open', title: 'View Forecast' },
            { action: 'dismiss', title: 'Dismiss' }
        ]
    };

    event.waitUntil(
        self.registration.showNotification(payload.title, options)
    );
});

self.addEventListener('notificationclick', function(event) {
    event.notification.close();

    if (event.action === 'dismiss') {
        return;
    }

    const targetUrl = (event.notification.data && event.notification.data.url)
        ? event.notification.data.url
        : '/Weather/';

    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function(clientList) {
            for (let i = 0; i < clientList.length; i++) {
                const client = clientList[i];
                if (client.url && client.url.includes(targetUrl) && 'focus' in client) {
                    return client.focus();
                }
            }
            if (clients.openWindow) {
                return clients.openWindow(targetUrl);
            }
        })
    );
});
