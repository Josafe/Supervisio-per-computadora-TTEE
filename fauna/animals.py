"""Troba tots els animals d'una foto amb Grounding DINO, que busca el que se li escriu (RF-23).

RF-DETR només coneix els tipus de COCO: d'una granota no en diu res, o en diu «ocell». Aquest troba gairebé
tots els animals, però també en veu on no n'hi ha, i és massa lent per al vídeo (docs/resultats.md, 18).
"""
from pathlib import Path

from fauna.detector import ANIMAL, COCO_ANIMALS, solapament

MODEL = Path(__file__).resolve().parent.parent / "models" / "grounding-dino-tiny"
FRASE = "animal."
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

        self.torch, self.aparell = torch, "cuda" if torch.cuda.is_available() else "cpu"
        self.prepara = AutoProcessor.from_pretrained(MODEL, local_files_only=True)
        self.model = GroundingDinoForObjectDetection.from_pretrained(MODEL, local_files_only=True).to(self.aparell).eval()

    def deteccions(self, imatge, llindar=0.3):
        """Retorna [(ANIMAL, caixa, confiança)]. N'hi pot haver de repetides: les treu ajunta_animals()."""
        llindar = max(llindar, MINIM)
        entrades = self.prepara(images=imatge, text=FRASE, return_tensors="pt").to(self.aparell)
        with self.torch.inference_mode(), self.torch.autocast(self.aparell, enabled=self.aparell == "cuda"):
            sortida = self.model(**entrades)
        sortida.logits, sortida.pred_boxes = sortida.logits.float(), sortida.pred_boxes.float()
        trobats = self.prepara.post_process_grounded_object_detection(
            sortida, entrades["input_ids"], threshold=llindar, text_threshold=llindar,
            target_sizes=[imatge.size[::-1]])[0]
        return [(ANIMAL, tuple(caixa), confianca)
                for caixa, confianca in zip(trobats["boxes"].tolist(), trobats["scores"].tolist())]
