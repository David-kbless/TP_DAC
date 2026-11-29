package org.ensimag.produit_service.controller;

// Corps JSON attendus par le contrôleur (records = classes de données immuables)
public final class ProduitRequetes {

    private ProduitRequetes() {}

    // POST
    public record NouveauProduit(String nom, int quantite, double prix) {}

    // PUT
    public record NouvelleQuantite(int quantite) {}

    public record NouveauPrix(double prix) {}
    
}
