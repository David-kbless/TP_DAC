package org.ensimag.produit_service.service;

import java.util.List;

import org.ensimag.produit_service.repository.ProduitRepository;
import org.springframework.stereotype.Service;
import org.ensimag.produit_service.evenement.ProduitEvenementPublisher;
import org.ensimag.produit_service.evenement.TypeEvenement;
import org.ensimag.produit_service.exception.ProduitIntrouvableException;
import org.ensimag.produit_service.model.Produit;

@Service 
public class ProduitService {

    private final ProduitRepository produitRepository;
    private final ProduitEvenementPublisher publisher;

    public ProduitService(ProduitRepository prodRepo, ProduitEvenementPublisher publisher) {
        this.produitRepository = prodRepo;
        this.publisher = publisher;
    }

    public List<Produit> listerProduits() {
        return produitRepository.findAll();
    }

    public Produit trouverProduit(Long id) {
        return produitRepository.findById(id)
                .orElseThrow(() -> new ProduitIntrouvableException(id));
    }

    public Produit ajouteProduit(String nom, int quantite, double prix) {
        Produit cree = produitRepository.save(new Produit(nom, quantite, prix));
        publisher.publier(TypeEvenement.AJOUT, cree);
        return cree;
    }

    public Produit modifierQuantite(Long id, int quantite) {
        Produit prod = trouverProduit(id);
        prod.setQuantite(quantite);
        Produit modifie = produitRepository.save(prod);
        publisher.publier(TypeEvenement.QUANTITE_MODIFIEE, prod);
        return modifie;
    }

    public Produit modifierPrix(Long id, double prix) {
        Produit prod = trouverProduit(id);
        prod.setPrix(prix);
        Produit modifie = produitRepository.save(prod);
        publisher.publier(TypeEvenement.PRIX_MODIFIE, prod);
        return modifie;
    }

    public void supprimerProduit(Long id) {
        Produit prod = trouverProduit(id);
        produitRepository.delete(prod);
        publisher.publier(TypeEvenement.SUPPRESSION, prod);
    }
    
}
