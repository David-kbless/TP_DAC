package org.ensimag.facture_service.model;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToMany;

@Entity 
public class Facture {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private LocalDateTime dateCreation;

    @OneToMany(cascade = CascadeType.ALL, orphanRemoval = true, fetch = FetchType.EAGER)
    @JoinColumn(name = "facture_id")
    private List<LigneFacture> lignes = new ArrayList<>();

    protected Facture() {}

    public Facture(List<LigneFacture> lignes) {
        this.dateCreation = LocalDateTime.now();
        this.lignes.addAll(lignes);
    }

    public Long getId() { return id; }

    public LocalDateTime getDateCreation() { return dateCreation; }

    public List<LigneFacture> getLignes() { return lignes; }

    // Nombre total d'articles (somme des quantités)
    public int getNombreProduits() {
        return lignes.stream().mapToInt(ligne -> ligne.getQuantite()).sum();
    }

    // Prix total de la commande, arrondi au centime
    public double getPrixTotal() {
        double total = lignes.stream().mapToDouble(ligne -> ligne.getSousTotal()).sum();
        return Math.round(total * 100) / 100.0;
    }

    // Ligne dont le prix unitaire est le plus élevé
    public LigneFacture getProduitLePlusCher() {
        return lignes.stream()
                .max(Comparator.comparingDouble(ligne -> ligne.getPrixUnitaire()))
                .orElse(null);
    }
    
}
