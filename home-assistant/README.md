# home-assistant

Features skills and GitOps managed dashboards and home automation configurations. Serves as a voice assistant using voice models trained by [voice-training](https://github.com/kai-wei-mo/voice-training). Wake word trained in [wake-word-training](https://github.com/kai-wei-mo/wake-word-training) and configured in [ansible](https://github.com/kai-wei-mo/homelab-ansible) due to the involvement of hardware (microphone) and available firmware (e.g. `ESP32-S3`).

## Skills

Each skill is one file in `config/packages/`.

After changing a file in `config/`, rollout restart Home Assistant:

```bash
kubectl -n home-assistant rollout restart deployment/home-assistant
```

## Speech-to-text

`whisper` turns English speech into text. Connect it once in Home Assistant:

1. Go to Settings > Devices & services > Add integration > Wyoming Protocol. Enter host `whisper` and port `10300`.
2. Go to Settings > Voice assistants, open the assistant, and choose it under Speech-to-text and Google Translate under Text-to-speech.

## Govee key

```bash
kubectl create secret generic govee -n home-assistant \
  --from-literal=GOVEE_API_KEY='...' \
  --from-literal=GOVEE_DEVICE_ID='...' \
  --dry-run=client -o json \
| kubeseal --format yaml > sealed-govee.yaml
```
