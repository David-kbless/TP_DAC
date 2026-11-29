package org.ensimag.facture_service.model;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;

@Entity 
public class LigneFacture {

    @Id 
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private Long produitId;
    private String nomProduit;
    private double prixUnitaire;
    private int quantite;

    protected LigneFacture() {}

    public LigneFacture(Long produitId, String nomProduit, double prixUnitaire, int quantite) {
        this.produitId = produitId;
        this.nomProduit = nomProduit;
        this.prixUnitaire = prixUnitaire;
        this.quantite = quantite;
    }

    public Long getId() { return id; }

    public Long getProduitId() { return produitId; }

    public String getNomProduit() { return nomProduit; }

    public double getPrixUnitaire() { return prixUnitaire; }

    public int getQuantite() { return quantite; }

    public double getSousTotal() {
        return Math.round(prixUnitaire * quantite * 100) / 100.0;
    }
    
}
