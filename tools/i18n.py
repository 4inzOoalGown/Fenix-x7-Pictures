"""Texts in English, German, Spanish and French."""

import locale
import os

LANGS = ("en", "de", "es", "fr")

T = {
    # Watch
    "w_no_photos": {"en": "No pictures", "de": "Keine Bilder", "es": "Sin fotos", "fr": "Aucune photo"},
    "w_info_on": {"en": "Show picture info", "de": "Bildinfo ein", "es": "Mostrar info", "fr": "Afficher infos"},
    "w_info_off": {"en": "Hide picture info", "de": "Bildinfo aus", "es": "Ocultar info", "fr": "Masquer infos"},
    "w_slideshow_start": {"en": "Start slideshow", "de": "Diashow starten", "es": "Iniciar presentación",
                          "fr": "Lancer diaporama"},
    "w_slideshow_stop": {"en": "Stop slideshow", "de": "Diashow stoppen", "es": "Parar presentación",
                         "fr": "Arrêter diaporama"},
    "w_auto": {"en": "Auto", "de": "Auto", "es": "Auto", "fr": "Auto"},
    "w_pan_v": {"en": "Up/Down", "de": "Hoch/Runter", "es": "Arriba/Abajo", "fr": "Haut/Bas"},
    "w_pan_h": {"en": "Left/Right", "de": "Links/Rechts", "es": "Izq./Der.", "fr": "Gauche/Droite"},
    "w_zoom": {"en": "Zoom +/-", "de": "Zoom +/-", "es": "Zoom +/-", "fr": "Zoom +/-"},
    "w_steps": {"en": "steps", "de": "Schritte", "es": "pasos", "fr": "pas"},
    "w_bpm": {"en": "bpm", "de": "bpm", "es": "ppm", "fr": "bpm"},

    # Photos
    "unsupported_image": {"en": "'{name}' is not a supported picture (PNG, JPG, WEBP, HEIC ...).",
                          "de": "'{name}' ist kein unterstütztes Bild (PNG, JPG, WEBP, HEIC ...).",
                          "es": "'{name}' no es una imagen compatible (PNG, JPG, WEBP, HEIC ...).",
                          "fr": "'{name}' n'est pas une image prise en charge (PNG, JPG, WEBP, HEIC ...)."},
    "empty_file": {"en": "'{name}' is empty.", "de": "'{name}' ist leer.", "es": "'{name}' está vacío.",
                   "fr": "'{name}' est vide."},
    "broken_image": {"en": "'{name}' is damaged or not a valid picture.",
                     "de": "'{name}' ist beschädigt oder kein gültiges Bild.",
                     "es": "'{name}' está dañado o no es una imagen válida.",
                     "fr": "'{name}' est endommagé ou n'est pas une image valide."},
    "heic_missing": {"en": "HEIC pictures (iPhone) need the package 'pillow-heif', which could not be installed. Please save the picture as JPG.",
                     "de": "HEIC-Bilder (iPhone) brauchen das Paket 'pillow-heif', das nicht installiert werden konnte. Bitte das Bild als JPG speichern.",
                     "es": "Las imágenes HEIC (iPhone) necesitan el paquete 'pillow-heif', que no se pudo instalar. Guarda la imagen como JPG.",
                     "fr": "Les images HEIC (iPhone) nécessitent le paquet 'pillow-heif', qui n'a pas pu être installé. Enregistre l'image en JPG."},
    "photo_not_found": {"en": "Picture not found.", "de": "Bild nicht gefunden.", "es": "Imagen no encontrada.",
                        "fr": "Image introuvable."},
    "samples_missing": {"en": "The folder 'samples' is missing or empty.",
                        "de": "Der Ordner 'samples' fehlt oder ist leer.",
                        "es": "La carpeta 'samples' no existe o está vacía.",
                        "fr": "Le dossier 'samples' est absent ou vide."},
    "unknown_setting": {"en": "Unknown setting: {name}", "de": "Unbekannte Einstellung: {name}",
                        "es": "Ajuste desconocido: {name}", "fr": "Réglage inconnu : {name}"},
    "invalid_value": {"en": "Invalid value for {name}: {value}", "de": "Ungültiger Wert für {name}: {value}",
                      "es": "Valor no válido para {name}: {value}", "fr": "Valeur invalide pour {name} : {value}"},
    "file_too_big": {"en": "File too large (at most {mb} MB).", "de": "Datei zu groß (höchstens {mb} MB).",
                     "es": "Archivo demasiado grande (máximo {mb} MB).", "fr": "Fichier trop volumineux ({mb} Mo maximum)."},
    "bad_request": {"en": "Invalid request.", "de": "Ungültige Anfrage.", "es": "Solicitud no válida.",
                    "fr": "Requête invalide."},
    "busy_build": {"en": "Please wait until the app has been built.",
                   "de": "Bitte warten, bis die App fertig erstellt ist.",
                   "es": "Espera a que la app termine de crearse.",
                   "fr": "Merci de patienter jusqu'à la fin de la création de l'app."},
    "busy_job": {"en": "Please wait until the current task has finished.",
                 "de": "Bitte warten, bis der laufende Vorgang fertig ist.",
                 "es": "Espera a que termine la tarea en curso.",
                 "fr": "Merci de patienter jusqu'à la fin de l'opération en cours."},
    "job_running": {"en": "A task is already running.", "de": "Es läuft bereits ein Vorgang.",
                    "es": "Ya hay una tarea en curso.", "fr": "Une opération est déjà en cours."},
    "unknown_target": {"en": "Unknown target.", "de": "Unbekanntes Ziel.", "es": "Destino desconocido.",
                       "fr": "Cible inconnue."},

    # Setup check
    "check_settings_ok": {"en": "einstellungen.ini is fine", "de": "einstellungen.ini ist in Ordnung",
                          "es": "einstellungen.ini está bien", "fr": "einstellungen.ini est correct"},
    "check_settings_bad": {"en": "einstellungen.ini is invalid", "de": "einstellungen.ini ist fehlerhaft",
                           "es": "einstellungen.ini no es válido", "fr": "einstellungen.ini est invalide"},
    "check_pillow": {"en": "Python + Pillow", "de": "Python + Pillow", "es": "Python + Pillow", "fr": "Python + Pillow"},
    "check_sdk_ok": {"en": "Garmin Connect IQ SDK found", "de": "Garmin Connect IQ SDK gefunden",
                     "es": "Garmin Connect IQ SDK encontrado", "fr": "Garmin Connect IQ SDK trouvé"},
    "check_sdk_missing": {"en": "Garmin Connect IQ SDK missing", "de": "Garmin Connect IQ SDK fehlt",
                          "es": "Falta el Garmin Connect IQ SDK", "fr": "Garmin Connect IQ SDK manquant"},
    "check_device_ok": {"en": "Watch model '{device}' installed in the SDK",
                        "de": "Uhrmodell '{device}' im SDK installiert",
                        "es": "Modelo '{device}' instalado en el SDK",
                        "fr": "Modèle '{device}' installé dans le SDK"},
    "check_device_missing": {"en": "Watch model '{device}' missing in the SDK",
                             "de": "Uhrmodell '{device}' fehlt im SDK",
                             "es": "Falta el modelo '{device}' en el SDK",
                             "fr": "Modèle '{device}' manquant dans le SDK"},
    "check_java_bundled": {"en": "Java (included)", "de": "Java (mitgeliefert)", "es": "Java (incluido)",
                           "fr": "Java (inclus)"},
    "check_java_ok": {"en": "Java found", "de": "Java gefunden", "es": "Java encontrado", "fr": "Java trouvé"},
    "check_java_missing": {"en": "Java not found", "de": "Java nicht gefunden", "es": "Java no encontrado",
                           "fr": "Java introuvable"},
    "java_help": {"en": "Install Java, e.g. Eclipse Temurin from https://adoptium.net/ (tick 'Add to PATH' and 'Set JAVA_HOME'), then restart the Foto-Uploader.",
                  "de": "Java installieren, z. B. Eclipse Temurin von https://adoptium.net/ ('Add to PATH' und 'Set JAVA_HOME' anhaken), danach den Foto-Uploader neu starten.",
                  "es": "Instala Java, p. ej. Eclipse Temurin de https://adoptium.net/ (marca 'Add to PATH' y 'Set JAVA_HOME') y reinicia el Foto-Uploader.",
                  "fr": "Installe Java, par ex. Eclipse Temurin depuis https://adoptium.net/ (coche 'Add to PATH' et 'Set JAVA_HOME'), puis redémarre le Foto-Uploader."},

    # Watch detection
    "watch_windows_only": {"en": "Watch detection only works on Windows.",
                           "de": "Die Uhr-Erkennung funktioniert nur unter Windows.",
                           "es": "La detección del reloj solo funciona en Windows.",
                           "fr": "La détection de la montre ne fonctionne que sous Windows."},
    "watch_search_failed": {"en": "Search failed ({err})", "de": "Suche fehlgeschlagen ({err})",
                            "es": "La búsqueda falló ({err})", "fr": "Échec de la recherche ({err})"},
    "watch_bad_answer": {"en": "Unexpected answer from the watch search.",
                         "de": "Unerwartete Antwort der Uhr-Suche.",
                         "es": "Respuesta inesperada de la búsqueda del reloj.",
                         "fr": "Réponse inattendue de la recherche de montre."},

    # Job
    "job_cancelled": {"en": "Cancelled.", "de": "Abgebrochen.", "es": "Cancelado.", "fr": "Annulé."},
    "job_done_install": {"en": "Done! The pictures are on the watch.", "de": "Fertig! Die Bilder sind auf der Uhr.",
                         "es": "¡Listo! Las fotos están en el reloj.", "fr": "Terminé ! Les photos sont sur la montre."},
    "job_done_build": {"en": "Done! The app has been built (bin\\PhotoGallery.prg).",
                       "de": "Fertig! Die App ist erstellt (bin\\PhotoGallery.prg).",
                       "es": "¡Listo! La app está creada (bin\\PhotoGallery.prg).",
                       "fr": "Terminé ! L'app est créée (bin\\PhotoGallery.prg)."},
    "job_unexpected": {"en": "Unexpected error: {err}", "de": "Unerwarteter Fehler: {err}",
                       "es": "Error inesperado: {err}", "fr": "Erreur inattendue : {err}"},
    "job_no_photos": {"en": "No pictures selected yet.", "de": "Es sind noch keine Bilder ausgewählt.",
                      "es": "Todavía no hay fotos seleccionadas.", "fr": "Aucune photo n'est encore sélectionnée."},
    "job_building": {"en": "Building the app", "de": "App wird erstellt", "es": "Creando la app",
                     "fr": "Création de l'app"},
    "job_wait_watch": {"en": "Waiting for the watch (connect via USB)", "de": "Warte auf die Uhr (per USB anstecken)",
                       "es": "Esperando el reloj (conéctalo por USB)", "fr": "En attente de la montre (brancher en USB)"},
    "job_installing": {"en": "Copying to the watch", "de": "Auf die Uhr kopieren", "es": "Copiando al reloj",
                       "fr": "Copie sur la montre"},
    "job_watch_timeout": {"en": "The watch was not found. The app is built - connect the watch and click 'Send to watch' again.",
                          "de": "Die Uhr wurde nicht gefunden. Die App ist fertig gebaut - Uhr anstecken und erneut 'Auf die Uhr laden' klicken.",
                          "es": "No se encontró el reloj. La app ya está creada: conecta el reloj y vuelve a pulsar 'Enviar al reloj'.",
                          "fr": "Montre introuvable. L'app est prête : branche la montre et clique à nouveau sur « Envoyer sur la montre »."},
    "job_install_windows_only": {"en": "Copying to the watch only works on Windows.",
                                 "de": "Das Kopieren auf die Uhr funktioniert nur unter Windows.",
                                 "es": "La copia al reloj solo funciona en Windows.",
                                 "fr": "La copie sur la montre ne fonctionne que sous Windows."},
    "job_install_failed": {"en": "Copying to the watch failed.", "de": "Das Kopieren auf die Uhr ist fehlgeschlagen.",
                           "es": "La copia al reloj falló.", "fr": "La copie sur la montre a échoué."},
    "job_install_tip": {"en": "Tip: close Garmin Express, reconnect the watch and try again.",
                        "de": "Tipp: Garmin Express schließen, Uhr neu anstecken und nochmal versuchen.",
                        "es": "Consejo: cierra Garmin Express, vuelve a conectar el reloj e inténtalo de nuevo.",
                        "fr": "Astuce : ferme Garmin Express, rebranche la montre et réessaie."},

    # Build steps
    "step_1": {"en": "Reading settings", "de": "Einstellungen lesen", "es": "Leyendo ajustes", "fr": "Lecture des réglages"},
    "step_2": {"en": "Checking Python packages", "de": "Python-Pakete prüfen", "es": "Comprobando paquetes de Python",
               "fr": "Vérification des paquets Python"},
    "step_3": {"en": "Finding pictures", "de": "Bilder suchen", "es": "Buscando fotos", "fr": "Recherche des photos"},
    "step_4": {"en": "Checking Garmin SDK", "de": "Garmin SDK prüfen", "es": "Comprobando el SDK de Garmin",
               "fr": "Vérification du SDK Garmin"},
    "step_5": {"en": "Optimizing pictures and creating zoom tiles", "de": "Bilder optimieren und Zoomkacheln erzeugen",
               "es": "Optimizando fotos y creando teselas de zoom", "fr": "Optimisation des photos et création des tuiles de zoom"},
    "step_6": {"en": "Checking developer key", "de": "Developer Key prüfen", "es": "Comprobando la clave de desarrollador",
               "fr": "Vérification de la clé développeur"},
    "step_6_images": {"en": "Pictures processed", "de": "Bilder verarbeitet", "es": "Fotos procesadas",
                      "fr": "Photos traitées"},
    "step_7": {"en": "Compiling the app", "de": "App kompilieren", "es": "Compilando la app", "fr": "Compilation de l'app"},
    "step_9": {"en": "Building the watch face", "de": "Zifferblatt erstellen", "es": "Creando la esfera",
               "fr": "Création du cadran"},
    "step_8": {"en": "Checking app size", "de": "Größe der App prüfen", "es": "Comprobando el tamaño de la app",
               "fr": "Vérification de la taille de l'app"},

    # Build errors
    "err_generic": {"en": "Building the app failed.", "de": "Das Erstellen der App ist fehlgeschlagen.",
                    "es": "No se pudo crear la app.", "fr": "La création de l'app a échoué."},
    "err_settings": {"en": "The settings are invalid.", "de": "Die Einstellungen sind fehlerhaft.",
                     "es": "Los ajustes no son válidos.", "fr": "Les réglages sont invalides."},
    "err_package": {"en": "A required component ({name}) could not be installed. Please check the internet connection.",
                    "de": "Ein benötigter Bestandteil ({name}) konnte nicht installiert werden. Bitte die Internetverbindung prüfen.",
                    "es": "No se pudo instalar un componente necesario ({name}). Comprueba la conexión a internet.",
                    "fr": "Un composant nécessaire ({name}) n'a pas pu être installé. Vérifie la connexion internet."},
    "err_no_photos": {"en": "No pictures found. Please add pictures first.",
                      "de": "Keine Bilder gefunden. Bitte zuerst Bilder hinzufügen.",
                      "es": "No se encontraron fotos. Añade fotos primero.",
                      "fr": "Aucune photo trouvée. Ajoute d'abord des photos."},
    "err_sdk_missing": {"en": "The Garmin Connect IQ SDK was not found. Please complete the one-time setup.",
                        "de": "Das Garmin Connect IQ SDK wurde nicht gefunden. Bitte die einmalige Einrichtung abschließen.",
                        "es": "No se encontró el Garmin Connect IQ SDK. Completa la configuración inicial.",
                        "fr": "Le Garmin Connect IQ SDK est introuvable. Termine la configuration initiale."},
    "err_device_missing": {"en": "The watch model '{device}' is not installed in the SDK. In the SDK Manager, open 'Devices', search for '{device}' and download it.",
                           "de": "Das Uhrmodell '{device}' ist im SDK nicht installiert. Im SDK Manager unter 'Devices' nach '{device}' suchen und herunterladen.",
                           "es": "El modelo '{device}' no está instalado en el SDK. En el SDK Manager, abre 'Devices', busca '{device}' y descárgalo.",
                           "fr": "Le modèle '{device}' n'est pas installé dans le SDK. Dans le SDK Manager, ouvre « Devices », cherche « {device} » et télécharge-le."},
    "err_all_broken": {"en": "None of the pictures could be processed (all damaged or invalid).",
                       "de": "Keines der Bilder konnte verarbeitet werden (alle beschädigt oder ungültig).",
                       "es": "No se pudo procesar ninguna foto (todas dañadas o no válidas).",
                       "fr": "Aucune photo n'a pu être traitée (toutes endommagées ou invalides)."},
    "err_too_big": {"en": "The app would be too large ({size}, limit {limit} KB). Use fewer pictures or a lower zoom setting (e.g. 'up to 3×' or 'up to 2×').",
                    "de": "Die App wäre zu groß ({size}, Grenze {limit} KB). Weniger Bilder verwenden oder einen kleineren Zoom wählen (z. B. „bis 3×“ oder „bis 2×“).",
                    "es": "La app sería demasiado grande ({size}, límite {limit} KB). Usa menos fotos o un zoom menor (p. ej. «hasta 3×» o «hasta 2×»).",
                    "fr": "L'app serait trop volumineuse ({size}, limite {limit} Ko). Utilise moins de photos ou un zoom plus faible (par ex. « jusqu'à 3× » ou « jusqu'à 2× »)."},
    "err_key": {"en": "There is a problem with the developer key (signature key of the app).",
                "de": "Es gibt ein Problem mit dem Developer Key (Signaturschlüssel der App).",
                "es": "Hay un problema con la clave de desarrollador (clave de firma de la app).",
                "fr": "Il y a un problème avec la clé développeur (clé de signature de l'app)."},
    "err_compiler_start": {"en": "The Garmin compiler could not be started. Is the SDK fully installed?",
                           "de": "Der Garmin-Compiler konnte nicht gestartet werden. Ist das SDK vollständig installiert?",
                           "es": "No se pudo iniciar el compilador de Garmin. ¿Está el SDK instalado por completo?",
                           "fr": "Le compilateur Garmin n'a pas pu démarrer. Le SDK est-il entièrement installé ?"},
    "err_compile": {"en": "Compiling the app failed.", "de": "Das Kompilieren der App ist fehlgeschlagen.",
                    "es": "La compilación de la app falló.", "fr": "La compilation de l'app a échoué."},
    "err_damaged": {"en": "The program files are damaged. Please reinstall the Foto-Uploader.",
                    "de": "Programmdateien sind beschädigt. Bitte den Foto-Uploader neu installieren.",
                    "es": "Los archivos del programa están dañados. Reinstala el Foto-Uploader.",
                    "fr": "Les fichiers du programme sont endommagés. Réinstalle le Foto-Uploader."},
    "hint_device": {"en": "The watch model is missing in the SDK (SDK Manager → Devices).",
                    "de": "Das Uhrmodell fehlt im SDK (SDK Manager → Devices).",
                    "es": "Falta el modelo de reloj en el SDK (SDK Manager → Devices).",
                    "fr": "Le modèle de montre manque dans le SDK (SDK Manager → Devices)."},
    "hint_key": {"en": "Problem with the developer key: rename the folder 'developer_key' and try again.",
                 "de": "Problem mit dem Developer Key: Ordner 'developer_key' umbenennen und erneut versuchen.",
                 "es": "Problema con la clave de desarrollador: cambia el nombre de la carpeta 'developer_key' e inténtalo de nuevo.",
                 "fr": "Problème avec la clé développeur : renomme le dossier 'developer_key' et réessaie."},
    "hint_api": {"en": "Please update the SDK in the SDK Manager.", "de": "Bitte das SDK im SDK Manager aktualisieren.",
                 "es": "Actualiza el SDK en el SDK Manager.", "fr": "Mets à jour le SDK dans le SDK Manager."},
    "hint_memory": {"en": "Not enough memory: close other programs and try again.",
                    "de": "Zu wenig Arbeitsspeicher: andere Programme schließen und erneut versuchen.",
                    "es": "Memoria insuficiente: cierra otros programas e inténtalo de nuevo.",
                    "fr": "Mémoire insuffisante : ferme d'autres programmes et réessaie."},
    "hint_java": {"en": "Java was not found.", "de": "Java wurde nicht gefunden.", "es": "No se encontró Java.",
                  "fr": "Java est introuvable."},
    "hint_image": {"en": "Problem with a picture: please replace it.", "de": "Problem mit einem Bild: bitte ersetzen.",
                   "es": "Problema con una foto: sustitúyela.", "fr": "Problème avec une photo : remplace-la."},
    "port_no_sdk": {"en": "No installed Garmin SDK found on this PC to copy. Please complete the setup first.",
                    "de": "Auf diesem PC wurde kein installiertes Garmin SDK zum Kopieren gefunden. Bitte zuerst die Einrichtung abschließen.",
                    "es": "No se encontró ningún Garmin SDK instalado en este PC para copiar. Completa primero la configuración.",
                    "fr": "Aucun Garmin SDK installé à copier n'a été trouvé sur ce PC. Termine d'abord la configuration."},
    "port_failed": {"en": "Copying failed: {err}", "de": "Kopieren fehlgeschlagen: {err}",
                    "es": "La copia falló: {err}", "fr": "La copie a échoué : {err}"},
    "details_below": {"en": "Details: see 'Show details'.", "de": "Einzelheiten: siehe „Details anzeigen“.",
                      "es": "Más información: ver «Mostrar detalles».", "fr": "Plus d'infos : voir « Afficher les détails »."},
}


def system_lang():
    try:
        if os.name == "nt":
            import ctypes
            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            code = {0x07: "de", 0x0A: "es", 0x0C: "fr", 0x09: "en"}.get(primary)
            if code:
                return code
        loc = (locale.getlocale()[0] or os.environ.get("LANG") or "").lower()
        for code in LANGS:
            if loc.startswith(code):
                return code
    except Exception:
        pass
    return "en"


def resolve(lang):
    lang = (lang or "").strip().lower()[:2]
    return lang if lang in LANGS else system_lang()


def tr(key, lang="en", **kw):
    entry = T.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry["en"]
    try:
        return text.format(**kw)
    except (KeyError, IndexError, ValueError):
        return text
