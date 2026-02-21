// Minimal Service Worker to satisfy PWA installation requirements
const CACHE_NAME = 'companion-app-v1';
const urlsToCache = [
    '/',
    '/static/style.css',
    '/static/timesheet.js',
    '/static/manifest.json',
    '/static/AppIcons/CAI-Logo.png',
    '/static/AppIcons/android/mipmap-xxxhdpi/ic_launcher.png'
];

self.addEventListener('install', event => {
    // Perform install steps
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => {
                console.log('Opened cache');
                return cache.addAll(urlsToCache);
            })
    );
    self.skipWaiting();
});

self.addEventListener('fetch', event => {
    event.respondWith(
        fetch(event.request)
            .catch(() => {
                return caches.match(event.request);
            })
    );
});

self.addEventListener('activate', event => {
    event.waitUntil(self.clients.claim());
});
