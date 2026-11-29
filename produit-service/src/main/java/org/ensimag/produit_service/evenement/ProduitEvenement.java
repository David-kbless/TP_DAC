package org.ensimag.produit_service.evenement;

// Message publié sur Kafka à chaque changement d'un produit
public record ProduitEvenement(TypeEvenement type, Long produitId, String nom, int quantite, double prix) {}