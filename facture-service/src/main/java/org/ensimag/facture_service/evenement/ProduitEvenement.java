package org.ensimag.facture_service.evenement;

// Copie locale du message publié par produit-service (mêmes noms de champs que le JSON)
public record ProduitEvenement(TypeEvenement type, Long produitId, String nom, int quantite, double prix) {}