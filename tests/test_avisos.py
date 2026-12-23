import unittest

from fauna.avisos import DUBTOSA, HABITUAL, INESPERADA, carrega_llista, classifica

LLISTA = {
    "Tot l'any": {"recents": 500, "mesos": [40] * 12},
    "Estiuenca": {"recents": 300, "mesos": [0, 0, 0, 20, 80, 90, 70, 40, 0, 0, 0, 0]},
    "Rara": {"recents": 9, "mesos": [1] * 12},
    "Just al minim": {"recents": 10, "mesos": [1] * 12},
}


class TestClassifica(unittest.TestCase):
    def prova(self, esperat, especie, mes=5, confianca=0.9, **opcions):
        self.assertEqual(classifica(especie, mes, confianca, LLISTA, **opcions), esperat)

    def test_habitual(self):
        self.prova(HABITUAL, "Tot l'any")

    def test_no_es_a_la_llista(self):
        self.prova(INESPERADA, "Ocell desconegut")

    def test_massa_poques_observacions(self):
        self.prova(INESPERADA, "Rara")

    def test_just_al_minim_es_habitual(self):
        self.prova(HABITUAL, "Just al minim")

    def test_fora_d_epoca(self):
        self.prova(INESPERADA, "Estiuenca", mes=1)

    def test_primer_i_ultim_mes_de_la_temporada(self):
        self.prova(HABITUAL, "Estiuenca", mes=4)
        self.prova(HABITUAL, "Estiuenca", mes=8)
        self.prova(INESPERADA, "Estiuenca", mes=3)
        self.prova(INESPERADA, "Estiuenca", mes=9)

    def test_poca_confianca_guanya_a_la_resta(self):
        self.prova(DUBTOSA, "Tot l'any", confianca=0.59)
        self.prova(DUBTOSA, "Ocell desconegut", confianca=0.59)

    def test_confianca_just_al_minim(self):
        self.prova(HABITUAL, "Tot l'any", confianca=0.6)

    def test_llindars_configurables(self):
        self.prova(DUBTOSA, "Tot l'any", confianca=0.9, confianca_minima=0.95)
        self.prova(HABITUAL, "Rara", minim_recents=5)

    def test_mes_incorrecte(self):
        for mes in (0, 13, -1):
            with self.subTest(mes=mes), self.assertRaises(ValueError):
                classifica("Tot l'any", mes, 0.9, LLISTA)


class TestDadesReals(unittest.TestCase):
    def test_flamenc_habitual_i_ibis_sagrat_inesperat(self):
        llista = carrega_llista()
        self.assertEqual(classifica("Phoenicopterus roseus", 5, 0.9, llista), HABITUAL)
        self.assertEqual(classifica("Threskiornis aethiopicus", 5, 0.9, llista), INESPERADA)


if __name__ == "__main__":
    unittest.main()
