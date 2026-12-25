// Rep els avisos encara que l'aplicació estigui tancada (RF-27). El navegador l'executa a part de les pantalles.
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()))

self.addEventListener('push', (e) => {
  const avis = e.data ? e.data.json() : { titol: 'Fauna del Delta', text: 'Hi ha un avís nou.', cami: '/repas' }
  e.waitUntil(self.registration.showNotification(avis.titol, {
    body: avis.text, tag: avis.etiqueta, renotify: Boolean(avis.etiqueta), icon: '/icona-192.png', badge: '/insignia.png', lang: 'ca', data: { cami: avis.cami },
  }))
})

self.addEventListener('notificationclick', (e) => {
  e.notification.close()
  const desti = new URL(e.notification.data?.cami ?? '/', self.location.origin)
  if (desti.origin !== self.location.origin) return
  e.waitUntil(self.clients.openWindow(desti.href))
})
