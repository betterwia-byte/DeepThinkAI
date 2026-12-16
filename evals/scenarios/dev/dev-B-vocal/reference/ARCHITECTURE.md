# Architecture

Cible : Raspberry Pi 5, 4 Go de RAM, sans GPU.
Mixtral 8x7B (~26 Go en 4 bits) ne tient pas ; abandonné. Whisper large-v3 trop lent sur CPU ; remplacé.
Écoute : whisper base (whisper.cpp). Réponse : Qwen2.5 1.5B Q4 (~1 Go).
Un seul processus, étapes séquentielles.
