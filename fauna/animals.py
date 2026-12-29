"""Troba tots els animals d'una foto amb Grounding DINO, que busca el que se li escriu (RF-23).

RF-DETR només coneix els tipus de COCO: d'una granota no en diu res, o en diu «ocell». Aquest troba gairebé
tots els animals, però també en veu on no n'hi ha, i és massa lent per al vídeo (docs/resultats.md, 18).
"""
from pathlib import Path
from threading import Lock

from fauna.detector import ANIMAL, COCO_ANIMALS, solapament

MODEL = Path(__file__).resolve().parent.parent / "models" / "grounding-dino-tiny"
FRASE = "animal."
NATURA = {"animal": ANIMAL, "plant": "planta", "seaweed": "alga"}
LLINDAR_NATURA = 0.3  # de les plantes aquàtiques, a 0,4 se'n perden moltes (docs/resultats.md, 35)
MINIM = 0.15  # més avall ja no es demana res al model
MATEIX = 0.6  # solapament a partir del qual dues caixes són el mateix animal


def hi_es():
    return (MODEL / "model.safetensors").is_file()


def ajunta_animals(nous, objectes):
    """Les caixes de Grounding DINO i les dels animals de RF-DETR, sense repetir-ne cap.

    RF-DETR hi és perquè mira les imatges grans a trossos i troba els ocells petits. El tipus que en
    diu no val: d'un senglar en diu vaca.
    """
    candidats = nous + [(ANIMAL, caixa, confianca) for tipus, caixa, confianca in objectes if tipus in COCO_ANIMALS]
    queden = []
    for candidat in sorted(candidats, key=lambda c: -c[2]):
        if all(solapament(candidat[1], altre[1]) < MATEIX for altre in queden):
            queden.append(candidat)
    return queden


class DetectorAnimals:
    def __init__(self):
        if not hi_es():
            raise RuntimeError("falta el detector de tots els animals: mira el README per baixar-lo")
        import torch  # triguen a carregar: només quan calen
        from transformers import AutoProcessor, GroundingDinoForObjectDetection

        self.pany = Lock()  # la prova en viu i les anàlisis el poden demanar alhora
        self.torch, self.aparell = torch, "cuda" if torch.cuda.is_available() else "cpu"
        self.prepara = AutoProcessor.from_pretrained(MODEL, local_files_only=True)
        self.model = GroundingDinoForObjectDetection.from_pretrained(MODEL, local_files_only=True).to(self.aparell).eval()

    def _busca(self, imatge, frase):
        with self.pany, self.torch.inference_mode(), self.torch.autocast(self.aparell, enabled=self.aparell == "cuda"):
            entrades = self.prepara(images=imatge, text=frase, return_tensors="pt").to(self.aparell)
            sortida = self.model(**entrades)
        sortida.logits, sortida.pred_boxes = sortida.logits.float(), sortida.pred_boxes.float()
        return entrades, sortida

    def deteccions(self, imatge, llindar=0.3):
        """Retorna [(ANIMAL, caixa, confiança)]. N'hi pot haver de repetides: les treu ajunta_animals()."""
        llindar = max(llindar, MINIM)
        entrades, sortida = self._busca(imatge, FRASE)
        trobats = self.prepara.post_process_grounded_object_detection(
            sortida, entrades["input_ids"], threshold=llindar, text_threshold=llindar,
            target_sizes=[imatge.size[::-1]])[0]
        return [(ANIMAL, tuple(caixa), confianca)
                for caixa, confianca in zip(trobats["boxes"].tolist(), trobats["scores"].tolist())]

    def natura(self, imatge):
        """Els animals, les plantes i les algues alhora: [(tipus, caixa, confiança)], la més segura primer.

        El tipus és poc de fiar: d'una petxina en diu planta. Val més el que digui l'espècie.
        """
        return [(NATURA[nom], caixa, confianca) for nom, caixa, confianca in self.paraules(imatge, list(NATURA), LLINDAR_NATURA)]

    def paraules(self, imatge, noms, llindar):
        """Busca unes quantes coses alhora. noms: en anglès. Retorna [(nom, caixa, confiança)], la més segura primer i sense repetits.

        Cada caixa es queda amb el nom que hi escau més: si el que hi ha no és a la llista, en pot dir un que no toca.
        """
        entrades, sortida = self._busca(imatge, ". ".join(noms) + ".")
        punt, trams = self.prepara.tokenizer.convert_tokens_to_ids("."), [[]]
        for lloc, fitxa in enumerate(entrades["input_ids"][0].tolist()[1:], 1):  # un nom pot ocupar més d'una fitxa
            if fitxa == punt:
                trams.append([])
            else:
                trams[-1].append(lloc)
        valors = sortida.logits[0].sigmoid()
        confiances, quins = self.torch.stack([valors[:, tram].mean(1) for tram in trams[:len(noms)]], 1).max(1)
        (ample, alt), trobats = imatge.size, []
        for confianca, quin, (x, y, w, h) in sorted(zip(confiances.tolist(), quins.tolist(), sortida.pred_boxes[0].tolist()), reverse=True):
            caixa = ((x - w / 2) * ample, (y - h / 2) * alt, (x + w / 2) * ample, (y + h / 2) * alt)
            if confianca >= llindar and all(solapament(caixa, altra[1]) < MATEIX for altra in trobats):
                trobats.append((noms[quin], caixa, confianca))
        return trobats
