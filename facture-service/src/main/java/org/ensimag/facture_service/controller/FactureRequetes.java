package org.ensimag.facture_service.controller;

import java.util.List;

// Corps JSON attendus par le contrôleur
public final class FactureRequetes {

    private FactureRequetes() {}

    // Une ligne de la commande
    public record LigneCommande(Long produitId, int quantite) {}

    // POST /factures
    public record NouvelleFacture(List<LigneCommande> lignes) {}
}
