"""El repartiment dels models entre molts telèfons (RF-57)."""
import asyncio
import unittest

from fauna.torns import Ple, Torns


class TestTorns(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.torns, self.passen, self.porta = Torns(1, 3), [], asyncio.Event()

    async def fes(self, nom, convidat=False):
        async with self.torns.torn(convidat):
            self.passen.append(nom)
            await self.porta.wait()

    async def entra(self, *noms):
        """Cada nom és una tasca. Els que comencen per «c» són convidats."""
        feines = []
        for nom in noms:
            feines.append(asyncio.create_task(self.fes(nom, nom.startswith("c"))))
            await asyncio.sleep(0)
        return feines

    async def test_usuaris_i_convidats_passen_un_de_cada(self):
        feines = await self.entra("u1", "c1", "c2", "c3", "u2", "u3")
        self.assertEqual(self.passen, ["u1"])
        self.porta.set()
        await asyncio.gather(*feines)
        self.assertEqual(self.passen, ["u1", "c1", "u2", "c2", "u3", "c3"])
        self.assertEqual(self.torns.lliures, 1)

    async def test_si_la_cua_es_plena_ho_diu(self):
        feines = await self.entra("u1", "c1", "c2", "c3")
        with self.assertRaises(Ple):
            await self.fes("c4", True)
        feines += await self.entra("u2")  # la dels usuaris no s'omple amb convidats
        self.porta.set()
        await asyncio.gather(*feines)
        self.assertEqual((len(self.passen), self.torns.lliures), (5, 1))

    async def test_qui_se_n_va_no_gasta_cap_torn(self):
        feines = await self.entra("u1", "u2", "u3")
        feines[1].cancel()
        await asyncio.sleep(0)
        self.porta.set()
        await asyncio.gather(feines[0], feines[2])
        self.assertEqual((self.passen, self.torns.lliures), (["u1", "u3"], 1))

    async def test_qui_se_n_va_just_quan_li_toca_el_passa_al_seguent(self):
        async with self.torns.torn():
            segon, tercer = await self.entra("u2", "u3")
        segon.cancel()  # ja té el lloc donat, però encara no ho sap
        self.porta.set()
        await asyncio.gather(segon, tercer, return_exceptions=True)
        self.assertEqual((segon.cancelled(), self.passen, self.torns.lliures), (True, ["u3"], 1))

    async def test_un_error_no_es_queda_el_lloc(self):
        with self.assertRaises(ValueError):
            async with self.torns.torn():
                raise ValueError
        self.assertEqual(self.torns.lliures, 1)


if __name__ == "__main__":
    unittest.main()
