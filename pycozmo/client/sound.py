"""

Sound of the fork's Client: animation sound with the settings of the WWise sound banks, WEM files and speech.

"""

import struct

from .. import anim
from .. import anim_audio
from .. import anim_encoder
from .. import audio
from .. import client_upstream
from .. import exception
from .. import util
from .. import wwise_audio
from ..audiokinetic import hierarchy
from ..audiokinetic import resolver
from ..logger import logger_animation


__all__ = [
    "SoundMixin",
]


class SoundMixin(client_upstream.Client):
    """ Animation sound rendered with the settings of the sound banks, WEM playback and speech. """

    # Mixes animation sound. Created by load_anims(), if Cozmo's sound resources are available. Set it to None to
    # play animations without sound.
    anim_audio_mixer: anim_audio.AnimAudioMixer | wwise_audio.AnimAudioRenderer | None  # type: ignore[assignment]

    def load_anims(self, anim_dir: str | None = None) -> None:
        """Load animation clips; optionally provide a directory of extracted assets.

        Animation groups are loaded only for the standard asset installation.
        """
        standard_assets = anim_dir is None
        if standard_assets:
            util.check_assets()
            anim_dir = str(util.get_cozmo_anim_dir())
        metadata = anim_encoder.get_clip_metadata(str(anim_dir))
        groups = anim.load_animation_groups(str(util.get_cozmo_asset_dir())) if standard_assets else {}
        self._clip_metadata = metadata
        self._clips = {}
        self._ppclips = {}
        self.animation_groups = groups
        if standard_assets:
            self._load_anim_audio()

    def _load_anim_audio(self) -> None:
        """
        Create the mixer of animation sound, if Cozmo's sound resources are available.

        AnimAudioRenderer applies the settings of the sound banks. If it can't load them, AnimAudioMixer, which ignores
        these settings, replaces it.
        """
        self.anim_audio_mixer = None
        sound_dir = util.get_cozmo_sound_dir()
        if not sound_dir.is_dir():
            logger_animation.warning("Sound resources not found in {}. Animations play without sound.".format(
                sound_dir))
            return
        try:
            renderer = wwise_audio.AnimAudioRenderer.from_audio_dir(sound_dir)
            if not any(isinstance(obj, hierarchy.Event) for obj in renderer.resolver.hierarchy.objects.values()):
                raise exception.ResourcesNotFound("no sound events")
            self.anim_audio_mixer = renderer
            return
        except (exception.PyCozmoException, struct.error, OSError, ValueError) as e:
            logger_animation.warning("Failed to load the settings of the sound banks in {}: {!r}. Animations play "
                                     "with basic sound.".format(sound_dir, e))
        try:
            self.anim_audio_mixer = anim_audio.AnimAudioMixer(resolver.EventResolver.load(sound_dir))
        except (exception.PyCozmoException, AssertionError, struct.error, OSError, ValueError) as e:
            # The sound bank reader asserts on unexpected values. Animations still play.
            logger_animation.warning("Failed to load the sound resources in {}: {!r}. Animations play without "
                                     "sound.".format(sound_dir, e))

    def play_wem(self, fspec: str) -> None:
        """ Decode and play a WWise WEM file, see ``audio.load_wem()``. """
        self.anim_controller.play_audio(audio.load_wem(fspec))

    def say_text(self, text: str, *, voice: str = "en", words_per_minute: int = 175,
                 executable: str = "espeak-ng") -> None:
        """Speak text using a separately installed eSpeak NG executable."""
        packets = audio.synthesize_speech(text, voice=voice, words_per_minute=words_per_minute,
                                          executable=executable)
        self.anim_controller.play_audio(packets)
