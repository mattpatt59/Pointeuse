/* ═══════════════════════════════════════
   PHOTOS DES PROJETS (pointeuse_photos.jsonl) — CDC docs/cdc/suivi_photos.md, ADR 006
   Une ligne = une photo : fichier (relatif au dossier photos/ du poste), projet, date et
   heure, légende. Fichier en ajout seul : pour un même fichier, la dernière ligne l'emporte
   (« retiree » la masque).
   Mêmes règles de lecture que src/pointeuse/photos.py : les garder alignées avec l'ADR 006
   (jeu d'exemple commun tests/donnees/photos_exemple.jsonl).
   Utilise suivi.js (lecture JSON Lines, horodatage, citation des valeurs) : à charger après.
   Fonctions pures, sans page web : testées par tests/test_bilan_photos.py (moteur JS de Qt).
   Licence MIT (voir LICENSE du dépôt pointeuse).
═══════════════════════════════════════ */
'use strict';

const PHOTOS = {
    versionLigne: 1,                          // champ « v » (settings.VERSION_LIGNE_PHOTO)
    champsTexte:  ['horodatage', 'fichier', 'client', 'projet', 'date_photo', 'legende'],
    nomFichier:   /^pointeuse_photos.*\.jsonl$/i,   // « pointeuse_photos (1).jsonl » compris
};

/** Chemin relatif au dossier photos/, sans sortie possible (ni « .. », ni absolu, ni « \ », ni « : »). */
function photosCheminValide(fichier) {
    if (!fichier || fichier.startsWith('/') || fichier.includes('\\') || fichier.includes(':')) return false;
    return fichier.split('/').every(m => m !== '' && m !== '.' && m !== '..');
}

/** « 2026-12-07 10:15 » → Date ; null si illisible. */
function photosLireDate(texte) {
    if (typeof texte !== 'string') return null;
    return suiviLireHorodatage(texte + ':00');
}

/** Objet JSON → { element, remarques } ; lève Error(raison) si la ligne est refusée. */
function photosDepuisObjet(objet, poste) {
    if (objet === null || typeof objet !== 'object' || Array.isArray(objet)) {
        throw new Error("ce n'est pas un objet JSON");
    }
    if (objet.v !== PHOTOS.versionLigne) throw new Error('version de format inconnue : ' + suiviCite(objet.v));
    for (const champ of PHOTOS.champsTexte) {
        if (typeof objet[champ] !== 'string') throw new Error('champ « ' + champ + ' » manquant ou non textuel');
    }
    let retiree = false;
    if (Object.prototype.hasOwnProperty.call(objet, 'retiree')) retiree = objet.retiree;
    if (typeof retiree !== 'boolean') throw new Error('champ « retiree » non booléen');
    if (!photosCheminValide(objet.fichier)) throw new Error('chemin de photo refusé : ' + suiviCite(objet.fichier));
    if (!objet.client.trim() || !objet.projet.trim()) throw new Error('client ou projet vide');
    const horodatage = suiviLireHorodatage(objet.horodatage);
    if (!horodatage) throw new Error('horodatage illisible : ' + suiviCite(objet.horodatage));
    const datePhoto = photosLireDate(objet.date_photo);
    if (!datePhoto) throw new Error('date_photo illisible : ' + suiviCite(objet.date_photo));
    const photo = {
        horodatage, fichier: objet.fichier, client: objet.client, projet: objet.projet,
        datePhoto, legende: objet.legende, retiree, poste: poste || '',
    };
    return { element: photo, remarques: [] };
}

/** Contenu texte d'un pointeuse_photos.jsonl → { photos, avertissements } (ordre du fichier). */
function photosLire(texte, poste) {
    const lu = suiviLireLignes(texte, objet => photosDepuisObjet(objet, poste));
    return { photos: lu.elements, avertissements: lu.avertissements };
}

/** Ordre des codes de caractères (comme le tri de Python), pas l'ordre alphabétique de la langue. */
function photosComparerTextes(a, b) {
    if (a < b) return -1;
    if (a > b) return 1;
    return 0;
}

/**
 * Dernière ligne de chaque photo par (poste, fichier), sans les photos retirées, triées par
 * date de la photo puis par fichier. Listes de plusieurs postes : les concaténer avant.
 */
function photosRetenues(photos) {
    const dernieres = new Map();
    for (const p of photos) {
        const cle = JSON.stringify([p.poste, p.fichier]);
        dernieres.set(cle, p);
    }
    return [...dernieres.values()]
        .filter(p => !p.retiree)
        .sort((a, b) => (a.datePhoto - b.datePhoto) || photosComparerTextes(a.fichier, b.fichier));
}

/** Photos retenues entre du et au (jours inclus), groupées par projet : Map clé projet → liste. */
function photosParProjet(photos, du, au) {
    const debut = suiviJour(du);
    const finExclue = suiviAjouterJours(suiviJour(au), 1);
    const groupes = new Map();
    for (const p of photosRetenues(photos)) {
        if (p.datePhoto < debut || p.datePhoto >= finExclue) continue;
        const cle = suiviCleProjet(p.client, p.projet);
        if (!groupes.has(cle)) groupes.set(cle, []);
        groupes.get(cle).push(p);
    }
    return groupes;
}

/** « 07/12/2026 10:15 » pour la légende d'une photo. */
function photosLibelleDate(d) {
    return suiviDeux(d.getDate()) + '/' + suiviDeux(d.getMonth() + 1) + '/' + d.getFullYear()
        + ' ' + suiviDeux(d.getHours()) + ':' + suiviDeux(d.getMinutes());
}
