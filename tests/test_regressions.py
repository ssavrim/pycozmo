# mypy: disable-error-code="arg-type,assignment,dict-item,operator"
# These tests drive the code with simple stand-ins for the client, the robot packets and the clips.
import struct
import threading
from unittest.mock import patch

import pytest

import pycozmo
from pycozmo import audio, protocol_encoder


def test_pcm_encoding_is_a_byte_for_all_16_bit_samples():
    for start in range(-32768, 32768, 744):
        samples = list(range(start, min(start + 744, 32768)))
        encoded = audio.bytes_to_cozmo(struct.pack(f'<{len(samples)}h', *samples), 1, 1)
        assert len(encoded) == 744
        assert list(encoded[:len(samples)]) == [audio.encode_sample(s) for s in samples]
    # Silence is code 0 and positive/negative magnitudes are symmetric
    # (no bias, no +1).
    assert audio.encode_sample(-32768) == 0xFF
    assert audio.encode_sample(32767) == 0x7F
    assert audio.encode_sample(0) == 0x00
    assert audio.encode_sample(-1) == 0x00
    assert audio.encode_sample(1000) == 0x2F
    assert audio.encode_sample(-10000) == 0xE3
    assert audio.encode_sample(10000) == 0x63


def test_backpack_light_components_of_a_clip_are_fractions():
    import pycozmo
    from pycozmo import anim, anim_encoder as ae, lights
    light = ae.AnimLight.from_dict([1.0, 0.7, 0.0, 0.0])
    assert light.to_dict() == [1.0, 0.7, 0.0, 0.0]
    clip = ae.AnimClip("lights", [ae.AnimBackpackLights(duration_ms=33, middle=light)])
    packet = anim.PreprocessedClip.from_anim_clip(clip).keyframes[0][0]
    assert isinstance(packet, pycozmo.protocol_encoder.AnimBackpackLights)
    assert list(packet.colors)[2] == lights.Color(rgb=(255, 178, 0)).to_int16()


def test_wait_for_robot_requires_completed_initialization():
    client = pycozmo.Client()
    client.robot_fw_sig = {'version': 2381}
    client.serial_number = 123
    with pytest.raises(pycozmo.exception.ConnectionTimeout):
        client.wait_for_robot(timeout=0.01)
    with patch.object(client.conn, 'send'), patch.object(client.anim_controller, 'start'), \
            patch('pycozmo.client_upstream.time.sleep'):
        client._initialize_robot()
    client.wait_for_robot(timeout=0.01)


def test_wait_for_robot_supports_early_and_late_ready():
    client = pycozmo.Client()
    client._robot_ready.set()
    client.wait_for_robot(timeout=0)
    client._robot_ready.clear()
    timer = threading.Timer(0.02, client._robot_ready.set)
    timer.start()
    try:
        client.wait_for_robot(timeout=1)
    finally:
        timer.join()


def test_disconnect_clears_robot_readiness():
    client = pycozmo.Client()
    client._robot_found.set()
    client._robot_ready.set()
    with patch.object(client.conn, 'disconnect'):
        client.disconnect()
    with pytest.raises(pycozmo.exception.ConnectionTimeout):
        client.wait_for_robot(timeout=0)


def test_manual_initialization_waits_for_robot_found():
    client = pycozmo.Client(auto_initialize=False)
    with pytest.raises(pycozmo.exception.ConnectionTimeout):
        client.wait_for_robot(timeout=0)
    client._robot_found.set()
    client.wait_for_robot(timeout=0)


def test_original_animation_tracks_can_be_filtered():
    from pycozmo import anim, anim_encoder
    clip = anim_encoder.AnimClip('test', [
        anim_encoder.AnimHeadAngle(trigger_time_ms=10, angle_deg=5),
        anim_encoder.AnimLiftHeight(trigger_time_ms=10, height_mm=10),
    ])
    filtered = anim.PreprocessedClip.from_anim_clip(clip, allowed_types=(anim_encoder.AnimHeadAngle,))
    assert len(filtered.keyframes[10]) == 1
    assert isinstance(filtered.keyframes[10][0], protocol_encoder.AnimHead)
    both = anim.PreprocessedClip.from_anim_clip(clip)
    assert len(both.keyframes[10]) == 2


def test_custom_animation_directory_resets_cache():
    client = pycozmo.Client()
    client._ppclips['old'] = object()
    client.animation_groups = {'old': object()}
    with patch('pycozmo.anim_encoder.get_clip_metadata', return_value={'new': 1}) as loader:
        client.load_anims('/custom/animations')
    loader.assert_called_once_with('/custom/animations')
    assert client.anim_names == {'new'}
    assert client._ppclips == {}
    assert client.animation_groups == {}


def _wem(format_tag, channels, rate, data, fmt_extra=b""):
    """ WEM file; IMA ADPCM blocks are 0x24 bytes per channel. """
    fmt = struct.pack('<HHIIHHHH', format_tag, channels, rate, 0, 0x24 * channels, 4, 2, 0) + fmt_extra
    body = b'WAVE' + b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(data)) + data
    return b'RIFF' + struct.pack('<I', len(body)) + body


def _ima_blocks(levels):
    """ IMA ADPCM blocks of constant levels (code 0 at step index 0 adds nothing). """
    return b''.join(struct.pack('<hbB', level, 0, 0) + bytes(32) for level in levels)


def test_load_wem_mixes_channels_and_resamples(tmp_path):
    path = tmp_path / 'voice.wem'
    # Stereo blocks alternate between the channels: 0.5 s at 44,100 Hz.
    blocks = 345
    path.write_bytes(_wem(0x0002, 2, 44100, _ima_blocks([1000, 3000] * blocks)))
    packets = audio.load_wem(str(path))
    count = (blocks * 64 * audio.SAMPLE_RATE + 44099) // 44100
    assert len(packets) == (count + audio.SAMPLES_PER_FRAME - 1) // audio.SAMPLES_PER_FRAME
    assert packets[0].samples[100] == audio.encode_sample(2000)


def test_load_wem_rejects_data_that_cannot_be_decoded(tmp_path):
    path = tmp_path / 'voice.wem'
    path.write_bytes(b'RIFF\x04\0\0\0WAVX')
    with pytest.raises(ValueError, match='decoding failed'):
        audio.load_wem(str(path))


def test_load_wem_names_the_codebooks_download(tmp_path, monkeypatch):
    from pycozmo.audiokinetic import exception
    monkeypatch.setenv('PYCOZMO_DIR', str(tmp_path))
    path = tmp_path / 'voice.wem'
    path.write_bytes(_wem(0xffff, 1, 22050, bytes(64), fmt_extra=bytes(0x42 - 16)))
    with pytest.raises(exception.AudioKineticIOError, match='pycozmo_resources download'):
        audio.load_wem(str(path))


def test_load_wem_rejects_audio_over_duration_limit(tmp_path):
    path = tmp_path / 'voice.wem'
    path.write_bytes(_wem(0x0002, 1, 22050, _ima_blocks([0] * 200)))
    with pytest.raises(ValueError, match='duration'):
        audio.load_wem(str(path), max_seconds=0.5)
