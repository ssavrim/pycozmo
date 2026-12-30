"""

Sound of the fork's Client: animation sound with the settings of the WWise sound banks, WEM files and speech.

"""

import pathlib
import struct
from typing import Any

import numpy as np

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

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        #: Sounds played for the event IDs of RobotAudio keyframes, e.g. user sounds, by the mixers that the client
        #: creates. See ``register_anim_sound()``.
        self.anim_sounds = wwise_audio.SoundRegistry()
        super().__init__(*args, **kwargs)

    def register_anim_sound(self, event_id: int, samples: np.ndarray, sample_rate: float,
                            volume: float = 1.0) -> None:
        """
        Play a sound for an event ID of RobotAudio keyframes in ``play_anim()``, mixed like the sounds of the sound
        banks (keyframe volume and probabilities), see ``wwise_audio.SoundRegistry.register()``. Use IDs from 2 ** 40,
        which no WWise event can take; a registered sound replaces the event of the sound banks that has its ID.

        If the client has no mixer, e.g. without Cozmo's sound resources, it creates one that plays registered sounds
        only. Upstream's AnimAudioMixer, used when the sound banks cannot be read, does not play them.
        """
        self.anim_sounds.register(event_id, samples, sample_rate, volume)
        if self.anim_audio_mixer is None:
            self.anim_audio_mixer = wwise_audio.AnimAudioRenderer.empty(sounds=self.anim_sounds)
        elif isinstance(self.anim_audio_mixer, anim_audio.AnimAudioMixer):
            logger_animation.warning("The animation sound mixer cannot play registered sounds.")

    def unregister_anim_sound(self, event_id: int) -> None:
        """ Forget the sound registered for an event ID. """
        self.anim_sounds.unregister(event_id)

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
        self.singing_voice = None
        self.songs = {}
        if standard_assets:
            self._load_anim_audio()

    def _load_anim_audio(self) -> None:
        """
        Create the mixer of animation sound, if Cozmo's sound resources are available.

        AnimAudioRenderer applies the settings of the sound banks. If it can't load them, AnimAudioMixer, which ignores
        these settings, replaces it.
        """
        # Registered sounds play even without the sound resources.
        self.anim_audio_mixer = wwise_audio.AnimAudioRenderer.empty(sounds=self.anim_sounds) \
            if len(self.anim_sounds) else None
        sound_dir = util.get_cozmo_sound_dir()
        if not sound_dir.is_dir():
            logger_animation.warning("Sound resources not found in {}. Animations play without sound.".format(
                sound_dir))
            return
        try:
            renderer = wwise_audio.AnimAudioRenderer.from_audio_dir(sound_dir, sounds=self.anim_sounds)
            if not any(isinstance(obj, hierarchy.Event) for obj in renderer.resolver.hierarchy.objects.values()):
                raise exception.ResourcesNotFound("no sound events")
            self.anim_audio_mixer = renderer
            self._load_voice(sound_dir)
            return
        except (exception.PyCozmoException, struct.error, OSError, ValueError) as e:
            logger_animation.warning("Failed to load the settings of the sound banks in {}: {!r}. Animations play "
                                     "with basic sound.".format(sound_dir, e))
        try:
            self.anim_audio_mixer = anim_audio.AnimAudioMixer(resolver.EventResolver.load(sound_dir))
            self._load_voice(sound_dir, self.anim_audio_mixer)
        except (exception.PyCozmoException, AssertionError, struct.error, OSError, ValueError) as e:
            # The sound bank reader asserts on unexpected values. Animations still play.
            logger_animation.warning("Failed to load the sound resources in {}: {!r}. Animations play without "
                                     "sound.".format(sound_dir, e))

    def _load_voice(self, sound_dir: pathlib.Path, mixer: anim_audio.AnimAudioMixer | None = None) -> None:
        """
        Load Cozmo's singing voice and songs with upstream's method, which needs upstream's mixer.

        Resources prepared by the fork have the names of the sounds in ``AudioAssets``.
        """
        if not (sound_dir / "SoundbanksInfo.xml").exists():
            sound_dir /= "AudioAssets"
        if not (sound_dir / "SoundbanksInfo.xml").exists():
            logger_animation.debug("SoundbanksInfo.xml not found. Cozmo can't sing.")
            return
        try:
            mixer = mixer or anim_audio.AnimAudioMixer(resolver.EventResolver.load(sound_dir))
            self._load_singing(sound_dir, mixer)
        except (exception.PyCozmoException, AssertionError, struct.error, OSError, ValueError) as e:
            logger_animation.warning("Failed to load the singing voice: {!r}".format(e))

    def play_wem(self, fspec: str) -> None:
        """ Decode and play a WWise WEM file, see ``audio.load_wem()``. """
        self.anim_controller.play_audio(audio.load_wem(fspec))

    def say_text(self, text: str, *, voice: str = "en", words_per_minute: int = 175,
                 executable: str = "espeak-ng") -> None:
        """Speak text using a separately installed eSpeak NG executable."""
        packets = audio.synthesize_speech(text, voice=voice, words_per_minute=words_per_minute,
                                          executable=executable)
        self.anim_controller.play_audio(packets)
