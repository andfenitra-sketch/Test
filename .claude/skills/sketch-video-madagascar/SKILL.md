---
name: sketch-video-madagascar
description: Produit de bout en bout une vidéo humoristique courte (15–30 s, vertical 9:16, en français) pour la série de l'entrepreneur funny de Madagascar, sur Higgsfield — script, vidéo Seedance 2.0 Mini avec son visage, sa voix clonée calée sur les lèvres, ambiance, sous-titres incrustés, livraison d'un lien. Utilise ce skill dès que l'utilisateur demande une nouvelle vidéo, un nouveau sketch, un nouvel épisode, un sujet du quotidien malgache (argent, délestage, taxi-be, embouteillages, famille, vary, zébu, Jirama, mobile money…), « fais-moi une vidéo sur… », « prochaine vidéo », ou veut refaire / corriger une vidéo de la série (voix, sous-titres, casting), même s'il ne cite pas Higgsfield ni le mot « skill ».
---

# Sketch vidéo Madagascar — pipeline économique

Ce skill reproduit la démarche mise au point avec l'utilisateur (épisode pilote « Riche le 30, pauvre le 5 »). Il vise **~32 crédits par vidéo de 30 s** au lieu de ~214 en premium, avec **toujours le même visage et la même voix**.

## Ce qu'il faut savoir sur l'utilisateur (non négociable)

- **Entrepreneur funny à Madagascar**, série de vidéos sur le quotidien malgache. Il ne veut rien faire lui-même : Claude enchaîne tout.
- **Français uniquement.** Sa voix clonée sonne comme lui en français, pas en malgache. Les mots malgaches courants (dadabe, zébu, vary, taxi-be, ariary…) restent bienvenus dans un texte français.
- **Tout le monde doit avoir le type malgache des Hautes Terres**, pas « africain continental ». Il l'a corrigé explicitement : l'écrire dans chaque prompt vidéo.
- **Il ne sourit jamais en montrant les dents** : sourire bouche fermée, rictus. Seedance l'oublie souvent (constaté sur les deux versions pilotes) : le répéter dans chaque plan du prompt et le signaler à l'utilisateur si ça arrive quand même.
- **Sous-titres obligatoires.**
- Publication : **Facebook** (format vertical 9:16, Reels). L'utilisateur **valide chaque vidéo avant publication** : livre toujours le lien et une proposition de légende Facebook (2–3 lignes en français, quelques hashtags #Madagascar #Gasy #humour), puis attends son « ok » ; ne publie jamais rien toi-même.
- Il a dit « autorise toutes les prochaines validations » pendant le pilote. Une nouvelle vidéo coûte quand même des crédits : présente le script et le coût en un seul message, puis lance sans attendre s'il a déjà dit de ne pas lui demander. Dans le doute, une seule question courte.

## Ressources fixes (Higgsfield)

| Ressource | ID |
|---|---|
| Image de référence validée (visage) — `image_references` | `9af647e0-301b-4e2d-b6e6-ad5da7dae0e4` |
| Element « Moi – référence validée » | `63db985d-5f2c-493e-b6a5-66dbe4684d02` |
| Element « Moi – personnage principal » (8 photos) | `c55f5465-c2e0-4f40-be70-8601ebbded98` |
| Soul `soul_2` « Moi - personnage principal » (images) | `c0faa505-614b-45ef-b680-034ff951a141` |
| Voix clonée « Ma voix » (`voice_type: element`) | `a28f3bbd-9125-4fa3-add7-dc3e31919cfe` |

## Contraintes techniques de l'environnement

- Depuis le conteneur Claude Code, `upload.higgsfield.ai` et les CDN `cloudfront` sont **bloqués** : tout téléchargement, montage, upload se fait **dans `sandbox_exec`** (sandbox Higgsfield, avec ffmpeg, faster-whisper, numpy). Claude ne peut pas voir les vidéos autrement qu'en extrayant des images dans la sandbox et en les renvoyant via `image_paths`.
- `sandbox_exec` : en pratique tout appel au premier plan est coupé vers 60 s côté client, même avec `timeout_seconds: 120`. Tout ce qui peut dépasser ~45 s (Whisper `medium`, `sync_voice.py`, rendus ffmpeg, sous-titres) → `background: true`, puis des relectures courtes du log (`cat ~/.bg/<id>.exit; tail ~/.bg/<id>.log`). Jamais de boucle `sleep` d'attente dans un appel.
- Les fichiers sous `/home/user` de la sandbox survivent ~24 h, mais une sandbox neuve (`sandbox_created: true`) peut apparaître : re-télécharger ce qui manque.
- Upload d'un fichier produit dans la sandbox : `media_upload` **avant**, puis `curl -f -X PUT -H 'Content-Type: video/mp4' --upload-file … '<upload_url>'` dans la sandbox, puis `media_confirm` après HTTP 200.

## Le pipeline (dans l'ordre)

### 1. Script (≈ 30 s, 6 répliques)

Structure qui a marché :
1. **Accroche** absurde/fière (0–3 s).
2–3. **Escalade comique** du quotidien malgache (montage rapide, références locales).
4. **Personnage secondaire joué par lui** (ex. imitation de Dadabe) → pic comique.
5. **Le conseil utile**, face caméra, simple et concret.
6. **Chute** qui rappelle l'accroche.

Règles d'écriture : ~80 mots maximum pour 30 s (la voix clonée lit plus lentement que les lèvres de Seedance) ; phrases courtes ; ponctuation nette (le calage se fait phrase par phrase sur `, : . … ! ?`).
Écris le script dans `script_manifest.json` : `{"blocks":[{"vo_line":"…"}, …]}` — une entrée par réplique, dans l'ordre.
Prévois aussi 3–4 **textes à l'écran** (ex. « LE 30 : RICHE 💰 ») pour une étape de montage ultérieure — ne jamais les demander au modèle vidéo (il écrit mal le texte).

### 2. Vidéo : 2 × 15 s en Seedance 2.0 Mini (≈ 30 crédits)

Une requête `generate_video_batch` avec deux items (partie 1 = répliques 1–3, partie 2 = répliques 4–6), chacun :

```json
{"model":"seedance_2_0_mini","duration":15,"resolution":"720p","aspect_ratio":"9:16",
 "generate_audio":true,"genre":"comedy",
 "medias":[{"role":"image_references","value":"9af647e0-301b-4e2d-b6e6-ad5da7dae0e4"}],
 "prompt":"…"}
```

Gabarit de prompt (en anglais, répliques en français entre guillemets) — voir `references/prompt-video.md` pour le texte complet et l'exemple du pilote. Points clés :
- « Vertical TikTok comedy sketch, realistic handheld smartphone footage in Antananarivo, Madagascar. »
- Casting : « Everyone is Malagasy from the highlands (light to medium warm brown skin, straight or slightly wavy black hair, soft almond-shaped eyes), no mainland African-looking people. »
- Personnage : « the man in the reference image: same face, slim cheeks, clean-shaven, short black hair with low fade, black t-shirt, thin gold chain; closed-mouth smile, never shows teeth. »
- « He speaks French only, male voice only, no on-screen text. »
- **Cadrage** : « medium shot, keep the lower fifth of the frame free of hands and props » — sinon les sous-titres n'ont aucune place (problème rencontré au pilote : visage, billets, bonbon, tirelire remplissaient tout l'écran).
- Découpage en plans avec horodatage `Shot 1 (0-3s): … "réplique"` : les lèvres suivent ces répliques, ce qui rend possible le calage de la voix clonée ensuite.

Avant de lancer : `estimate_video_cost` sur un item pour confirmer le prix (≈ 15 crédits par 15 s en 720p). Puis `jobs_wait` (≤ 15 s par appel) ; pour une attente longue, programmer un rappel `send_later` plutôt que boucler.

### 3. Assemblage (sandbox, gratuit)

Télécharger les deux résultats, concaténer en normalisant (24 fps, yuv420p, audio 48 kHz stéréo) :

```bash
ffmpeg -y -v error -i p1.mp4 -i p2.mp4 -filter_complex "[0:v]fps=24,format=yuv420p,setsar=1[v0];[1:v]fps=24,format=yuv420p,setsar=1[v1];[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -c:a aac -b:a 192k -movflags +faststart concat.mp4
```

### 4. Voix : TTS voix clonée, pas `voice_change` (≈ 2 crédits)

**Pourquoi** : `voice_change` garde le rythme et l'intonation de la voix inventée par le modèle vidéo ; selon le modèle, le résultat ne ressemble plus à l'utilisateur (constaté : Mini ≠ premium, alors que la hauteur était identique). La TTS avec la voix clonée est celle que l'utilisateur a validée (« ça sonne comme mon timbre »), et elle reste identique d'une vidéo à l'autre.

- `generate_audio_batch`, un item par réplique : `{"model":"seed_audio","prompt":"<réplique>","voice_id":"a28f3bbd-9125-4fa3-add7-dc3e31919cfe","voice_type":"element"}` — 0,3 crédit chacune.
- Écrire les nombres comme ils doivent être dits : « premier » (pas « 1er »), « deux cents ariary », « dix pour cent ».

### 5. Ambiance + calage sur les lèvres (sandbox, gratuit)

1. `separate_stems` sur `concat.mp4` (mode `two`) → `vocals.flac` (sert à repérer les lèvres) et `no_vocals.flac` (ambiance à garder).
2. Copier `scripts/sync_voice.py` dans la sandbox (heredoc `cat > ~/tools/sync_voice.py <<'PYEOF' … PYEOF`) et lancer en arrière-plan :
   ```bash
   python3 ~/tools/sync_voice.py --vocals stems/vocals.flac --tts tts/0.wav … tts/5.wav \
     --script script_manifest.json --out voice.wav --duration <durée de concat.mp4>
   ```
   Il transcrit les deux côtés avec Whisper, aligne sur le script, découpe en phrases et pose chaque phrase de la voix clonée au début de la phrase correspondante dans la vidéo, en l'accélérant au besoin (jamais plus de ×1,35, jamais ralentie). Lire le tableau imprimé : des `tempo` à 1,35 en série = script trop long → le dire à l'utilisateur (raccourcir la prochaine fois).
3. Mixer et remplacer l'audio :
   ```bash
   ffmpeg -y -v error -i concat.mp4 -i voice.wav -i stems/no_vocals.flac -filter_complex "[2:a]aresample=48000,volume=0.55[bg];[1:a]aformat=channel_layouts=stereo[v];[v][bg]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart voiced.mp4
   ```

### 6. Sous-titres (sandbox, gratuit)

Charger le workflow `/video-montage` (et sa référence `subtitles`) via `get_preset_instructions` pour connaître les scripts installés, puis :

```bash
bash ${HF_WORKFLOWS}/video-montage/scripts/fetch_fonts.sh
python3 ${HF_WORKFLOWS}/video-montage/scripts/audio_to_captions.py voice.wav --srt caps.srt --language fr --model medium --script script_manifest.json --max-words 4
python3 ${HF_WORKFLOWS}/video-montage/scripts/subtitle_paper_burn.py --in voiced.mp4 --srt caps.srt --out final.mp4 --style bold --no-caps --single-line --font-key montserrat --stroke-frac 0.06 --fontsize-frac 0.032 --bottom-frac 0.10 --profile default
```

- Transcrire **`voice.wav`** (voix propre) et non la vidéo mixée : meilleure précision. Le modèle `small` échoue sur ce français (similarité 0,70) → toujours `medium`.
- Le placement « safe » du workflow (zones protégées) a échoué au pilote car les sujets remplissaient tout le cadre ; l'utilisateur a validé le compromis **une ligne, petite, basse (`--bottom-frac 0.10`), jamais sur le visage**. Si la vidéo a bien un bas de cadre libre, on peut tenter `--profile safe` d'abord (voir la référence `caption-clearance`).

### 7. Contrôle visuel puis livraison

- Extraire une image au milieu de chaque sous-titre, les assembler en planche (`montage`), la renvoyer avec `image_paths` et **regarder vraiment** : texte présent et lisible, jamais sur le visage ni la bouche, casting malgache, pas de sourire avec les dents. Vérifier aussi durée vidéo ≈ audio (ffprobe).
- `media_upload` → PUT dans la sandbox → `media_confirm` → donner le lien.
- `balance` pour le solde restant.

## Message de livraison (format)

En français, court :
1. Lien de la vidéo.
2. Tableau des coûts réels (vidéo, voix, total) + solde restant + nombre de vidéos encore possibles.
3. Ce que l'utilisateur doit vérifier (sourire, casting, phrases accélérées, défauts de découpe des sous-titres).
4. Proposition pour la suite (prochain sujet, textes à l'écran).

## Pièges déjà rencontrés

- Seedance peut modifier légèrement une réplique : comparer la transcription de `vocals.flac` au script avant le calage (le script `sync_voice.py` tolère quelques mots mal entendus, pas une réplique différente).
- Une réplique trop longue pour le plan → la voix déborde sur le plan suivant ; mieux vaut raccourcir le script que dépasser ×1,35.
- Ne pas utiliser Seedance 2.5 (≈ 210 crédits / 30 s) sauf demande explicite de vidéo « vitrine ».
- Pour une vidéo conseil rapide sans jeu d'acteur, option encore moins chère : images Soul (`soul_2`, ~0,12 crédit) + narration voix clonée + sous-titres (≈ 5 crédits).
