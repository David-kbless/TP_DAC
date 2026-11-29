package org.ensimag.produit_service.model;

import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;

@Entity
public class Produit {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String nom;
    private int quantite;
    private double prix;

    // Permet à jpa de créer les objets lorsqu'il lit les données
    protected Produit() {}

    public Produit(String nom, int quantite, double prix) {
        this.nom = nom;
        this.prix = prix;
        this.quantite = quantite;
    }

    public Long getId() { return id;}

    public String getNom() { return nom;}

    public void setNom(String nom) { this.nom = nom;}

    public double getPrix() { return prix;}

    public void setPrix(double prix) { this.prix = prix;}

    public int getQuantite() {return quantite;}

    public void setQuantite(int quantite) {this.quantite = quantite;}
}
