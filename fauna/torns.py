"""Qui fa servir els models a la prova en viu, i en quin ordre, quan hi ha molts telèfons alhora (RF-57)."""
import asyncio
from collections import deque
from contextlib import asynccontextmanager


class Ple(Exception):
    """Ja n'hi ha massa esperant."""


class Torns:
    """Deixa passar uns quants alhora, i la resta s'espera per ordre d'arribada.

    Usuaris i convidats fan cues a part, i quan queda un lloc passen un de cada: per molts convidats que hi hagi, no deixen
    un usuari sense lloc, i al revés tampoc. Qui s'espera no ocupa cap fil: la resta de l'aplicació continua responent.
    """

    def __init__(self, alhora, esperen):
        self.lliures, self.esperen = alhora, esperen  # esperen: quants en caben a cada cua
        self.cues, self.ultima = (deque(), deque()), 0

    @asynccontextmanager
    async def torn(self, convidat=False):
        if self.lliures:  # si en queda cap, és que no s'espera ningú
            self.lliures -= 1
        else:
            await self._espera(self.cues[convidat])
        try:
            yield
        finally:
            self._passa()

    async def _espera(self, cua):
        if len(cua) >= self.esperen:
            raise Ple
        lloc = asyncio.get_running_loop().create_future()
        cua.append(lloc)
        try:
            await lloc
        except asyncio.CancelledError:
            if lloc in cua:
                cua.remove(lloc)
            elif not lloc.cancelled():  # se li acabava de donar, i ja no el vol
                self._passa()
            raise

    def _passa(self):
        for quina in (1 - self.ultima, self.ultima):
            while self.cues[quina]:
                lloc = self.cues[quina].popleft()
                if not lloc.done():
                    self.ultima = quina
                    lloc.set_result(None)
                    return
        self.lliures += 1
