"""Testes do contrato de historinha 3D original (contracts/story.json e tools/validate-story.py)."""
import copy
import importlib.util
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_validator():
    path = os.path.join(REPO, "tools", "validate-story.py")
    spec = importlib.util.spec_from_file_location("validate_story", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _valid_story():
    return {
        "version": 1,
        "slug": "mini-ventilador-calor-3d-v1",
        "castFormat": "stylized_animals",
        "status": "ready",
        "product": {
            "name": "Mini Ventilador Portátil USB",
            "referenceUrl": "https://www.tiktok.com/@exemplo/video/7724091128487644434",
            "referenceViews": 261000,
            "referenceLikes": 15000,
            "referenceLikesVerified": True,
            "referenceCart": True,
            "referenceFormat": "3d",
            "painPoint": "Calor absurdo no transporte e no trabalho sem ar-condicionado",
            "solutionRole": "Alívio imediato que cabe na mochila e salva o dia do protagonista",
            "realMediaSources": [
                "assets/cutout/produto-frente.png",
                "assets/cutout/produto-uso-real.png",
            ],
            "modeledIn3D": False,
        },
        "situation": {
            "premise": "Lucas tenta sobreviver ao calor das 14h improvisando um caderno como leque até o amigo aparecer tranquilo.",
            "relatabilityHook": "Todo mundo já derreteu às duas da tarde sem ar-condicionado.",
            "universalAudience": "Qualquer pessoa que pega sol, ônibus ou trabalha no calor",
            "setting": "Sala quente com janela aberta e ventilador fraco",
            "originalStory": True,
        },
        "characters": [
            {
                "id": "lucas",
                "name": "Lucas",
                "personality": "Dramático, trabalhador, sempre tenta improvisar na gambiarra antes de aceitar ajuda",
                "role": "protagonist",
                "subjectKind": "animal",
                "voiceId": "CstacWqMhJQlnfLPxRG4",
                "components": [
                    {"id": "char_quadruped_dog_v1", "variant": "caramelo_calor"}
                ],
                "subComponents": [
                    {"part": "eyes_catchlight", "animation": "pisca rápido e olha pro termômetro"},
                    {"part": "mouth", "animation": "visemas sincronizados com a fala e suspiro"},
                    {"part": "torso_breathe", "animation": "respiração ofegante contínua"},
                ],
            }
        ],
        "beats": [
            {
                "id": "b1", "phase": "hook", "tStart": 0.0, "tEnd": 2.5, "shot": "s01",
                "cameraMove": "push-in rápido no rosto suando",
                "action": "Lucas abana o rosto com um caderno enquanto o termômetro sobe",
                "sfx": ["whoosh_abanar", "ding_calor"],
                "componentsUsed": ["set_living_room_diorama_v1", "prop_thermometer_v1"],
                "animatedSubComponents": ["eyes_catchlight", "torso_breathe", "mercury_column"],
            },
            {
                "id": "b2", "phase": "escalation", "tStart": 2.5, "tEnd": 14.0, "shot": "s02",
                "cameraMove": "órbita média pela sala quente",
                "action": "O ventilador velho mal gira e as ondas de calor tomam conta da sala",
                "sfx": ["fan_rattle", "heat_hum"],
                "componentsUsed": ["prop_standing_fan_v1", "prop_stink_waves_v1"],
                "animatedSubComponents": ["fan_blades_spin", "wave_ribbons"],
            },
            {
                "id": "b3", "phase": "turning_point", "tStart": 14.0, "tEnd": 26.0, "shot": "s03",
                "cameraMove": "whip-pan para a mesa com a caneca",
                "action": "Amigo chega fresco sem uma gota de suor e mostra o segredo",
                "sfx": ["whip_pan", "pop_surpresa"],
                "componentsUsed": ["prop_mug_v1"],
                "animatedSubComponents": ["head_idle", "eyes_catchlight"],
            },
            {
                "id": "b4", "phase": "product_solution", "tStart": 26.0, "tEnd": 42.0, "shot": "s04",
                "cameraMove": "dolly-in cinematográfico no recorte real do produto",
                "action": "Foto original real do produto entra em cena com brilhos de alívio",
                "productRealMedia": True,
                "sfx": ["reveal_sparkle", "wind_breeze"],
                "componentsUsed": ["mat_real_product_card_v1", "prop_sparkles_v1"],
                "animatedSubComponents": ["sparkle_stars", "torso_breathe"],
            },
            {
                "id": "b5", "phase": "cta", "tStart": 42.0, "tEnd": 52.0, "shot": "s05",
                "cameraMove": "pull-back suave com personagem aliviado",
                "action": "Lucas sorri fresco e chama para o carrinho laranja",
                "sfx": ["cta_pop_click"],
                "componentsUsed": ["char_quadruped_dog_v1"],
                "animatedSubComponents": ["eyes_catchlight", "tail_wag"],
            },
        ],
        "memeEasterEggs": [
            {
                "meme": "farmando aura / 67",
                "placement": "Adesivo discreto '67 — farmando aura' colado na caneca da mesa",
                "shot": "s03",
                "subtletyNote": "Aparece no canto da mesa durante o whip-pan sem roubar foco do produto",
                "noDoubleEntendre": True,
            }
        ],
        "componentMap": {
            "reused": [
                {"id": "set_living_room_diorama_v1", "variant": "sala_calor"},
                {"id": "prop_mug_v1", "variant": "preta_fosca"},
                {"id": "mat_real_product_card_v1"},
            ],
            "created": [
                {
                    "id": "clothes_tshirt_meme_v1",
                    "category": "clothes",
                    "variantsPlanned": ["camiseta_preta_67", "camiseta_offwhite_aura"],
                    "description": "Camiseta estilizada em malha PBR com estampa parametrizável",
                }
            ],
        },
        "cta": {
            "delivery": "grito_desesperado",
            "speaker": "Lucas",
            "speakerKind": "character",
            "line": "Corre, pega o ventilador no carrinho!",
            "acting": "Lucas grita assustado e desesperado, olhos arregalados",
            "voice": {"intensity": "grito", "emotion": "assustado desesperado", "volume": "mais_alto", "model": "eleven_v4"},
        },
        "texturesAndLighting": {
            "lightingMood": "Sol quente da tarde virando brisa fria azulada no reveal",
            "setTextures": ["mat_tile_floor_v1", "wood_grain"],
            "characterTextures": ["mat_pbr_textured_v1", "mat_knit_fabric_v1"],
            "noFlatPlastic": True,
        },
    }


class TestStoryContract(unittest.TestCase):
    def setUp(self):
        self.mod = _load_validator()

    def test_valid_story_passes(self):
        self.assertEqual(self.mod.validate_story_data(_valid_story()), [])

    def test_rejects_low_or_unverified_likes_reference(self):
        for likes in (None, 58, 10000, "12000", True):
            s = _valid_story()
            s["product"]["referenceLikes"] = likes
            s["product"]["referenceViews"] = 5000000
            errs = self.mod.validate_story_data(s)
            self.assertTrue(any("referenceLikes" in e for e in errs), (likes, errs))
        s = _valid_story()
        s["product"]["referenceLikesVerified"] = False
        self.assertTrue(any("referenceLikesVerified" in e for e in self.mod.validate_story_data(s)))

    def test_views_are_informational_and_requires_cart_and_animation(self):
        s = _valid_story()
        s["product"]["referenceViews"] = 12000
        s["product"]["referenceLikes"] = 10001
        self.assertEqual(self.mod.validate_story_data(s), [])
        s["product"].pop("referenceViews")
        self.assertEqual(self.mod.validate_story_data(s), [])
        s["product"]["referenceCart"] = False
        self.assertTrue(any("referenceCart" in e for e in self.mod.validate_story_data(s)))
        s = _valid_story()
        s["product"]["referenceFormat"] = "live_action"
        self.assertTrue(any("referenceFormat" in e for e in self.mod.validate_story_data(s)))

    def test_delivered_legacy_story_does_not_need_new_fields(self):
        s = _valid_story()
        for k in ("referenceLikes", "referenceLikesVerified", "referenceCart", "referenceFormat"):
            s["product"].pop(k)
        self.assertEqual(self.mod.validate_story_data(s, legacy_delivered=True), [])

    def test_rejects_modeled_product(self):
        s = _valid_story()
        s["product"]["modeledIn3D"] = True
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("PROIBIDO modelar o produto" in e for e in errs), errs)

    def test_rejects_banned_character(self):
        s = _valid_story()
        s["characters"][0]["components"].append({"id": "character_v2"})
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("banido" in e for e in errs), errs)

    def test_rejects_missing_subcomponents_animation(self):
        s = _valid_story()
        s["characters"][0]["subComponents"] = [{"part": "olhos", "animation": ""}]
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("subComponents" in e or "subComponent" in e for e in errs), errs)

    def test_rejects_single_variant_created_component(self):
        s = _valid_story()
        s["componentMap"]["created"][0]["variantsPlanned"] = ["unica"]
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("2 variantes" in e for e in errs), errs)

    def test_rejects_fixed_opening_phrase(self):
        s = _valid_story()
        s["situation"]["relatabilityHook"] = "Eu sei que você sofre no calor todo dia."
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("abertura fixa" in e for e in errs), errs)

    def test_allows_playful_malicia_and_rejects_explicit_content(self):
        s = _valid_story()
        s["memeEasterEggs"][0].pop("noDoubleEntendre", None)
        s["memeEasterEggs"][0]["subtletyNote"] = "Clima de casal com malícia leve TikTok-safe"
        self.assertEqual(self.mod.validate_story_data(s), [])
        s["memeEasterEggs"][0]["subtletyNote"] = "cena com nudez e sexo explícito"
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("explícito" in e for e in errs), errs)

    def test_rejects_product_video_in_3d_story(self):
        s = _valid_story()
        s["product"]["realMediaSources"] = ["assets/product/clipe.mp4", "assets/product/foto.jpg"]
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("PROIBIDO vídeo de produto" in e for e in errs), errs)

    def test_rejects_unknown_reused_component(self):
        s = copy.deepcopy(_valid_story())
        s["componentMap"]["reused"].append({"id": "prop_que_nao_existe_v99"})
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("inexistente" in e for e in errs), errs)

    def test_new_story_requires_nonhuman_cast(self):
        s = _valid_story()
        s.pop("castFormat")
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("castFormat" in e for e in errs), errs)
        s = _valid_story()
        s["characters"][0].pop("subjectKind")
        errs = self.mod.validate_story_data(s)
        self.assertTrue(any("subjectKind" in e for e in errs), errs)

    def test_new_story_rejects_retired_acting_humans(self):
        for cid in ("char_rocketbox_native_v1", "char_studio_human_v1", "char_stylized_human_v2"):
            s = _valid_story()
            s["characters"][0]["components"] = [{"id": cid}]
            errs = self.mod.validate_story_data(s)
            self.assertTrue(any("aposentado" in e for e in errs), (cid, errs))
            s = _valid_story()
            s["componentMap"]["reused"].append({"id": cid})
            errs = self.mod.validate_story_data(s)
            self.assertTrue(any("aposentado" in e for e in errs), (cid, errs))

    def test_delivered_human_story_still_validates(self):
        path = os.path.join(REPO, "deliveries", "lencol-colchaz-casal-3d-v2", "contracts", "story.json")
        if os.path.isfile(path):
            self.assertEqual(self.mod.check_file(path), [])
            self.assertTrue(self.mod.is_delivered_story(path))
        self.assertFalse(self.mod.is_delivered_story(os.path.join(REPO, "work", "x", "contracts", "story.json")))


if __name__ == "__main__":
    unittest.main()
