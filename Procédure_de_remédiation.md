1. Révoquer ou désactiver les clés exposées chez le fournisseur sans attendre, au
plus tard sous 24 h comme le demande la PSSI, puis créer de nouvelles clés avec
seulement les droits nécessaires. Supprimer le texte du dépôt ne désactive pas
une clé.
2. Prévenir le propriétaire du service, l'équipe et le responsable sécurité avec un
canal adapté, sans recopier la valeur du secret dans un message ou dans le rapport.
3. Regarder les journaux du fournisseur, les connexions et les opérations effectuées
depuis l'exposition pour chercher une utilisation anormale. En cas de doute,
suivre la procédure d'incident de l'équipe.
4. Mettre les nouvelles valeurs dans un gestionnaire de secrets, supprimer les valeurs
du code courant et relancer les controles. Vérifier aussi les copies et les accès.
5. Si nécessaire, organiser la réécriture de l'historique avec l'équipe : elle réduit
la présence des valeurs dans le dépôt, mais oblige les collaborateurs à se
resynchroniser et ne nettoie pas automatiquement les clones, forks ou caches.
Elle ne remplace jamais la révocation de la clé exposée.