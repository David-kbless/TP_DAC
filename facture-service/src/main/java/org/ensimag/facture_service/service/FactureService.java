package org.ensimag.facture_service.service;

import java.util.List;

import org.ensimag.facture_service.client.ProduitClient;
import org.ensimag.facture_service.client.ProduitDto;
import org.ensimag.facture_service.controller.FactureRequetes.LigneCommande;
import org.ensimag.facture_service.exception.FactureIntrouvableException;
import org.ensimag.facture_service.model.Facture;
import org.ensimag.facture_service.model.LigneFacture;
import org.ensimag.facture_service.repository.FactureRepository;
import org.springframework.stereotype.Service;

@Service
public class FactureService {
    private final FactureRepository factureRepository;
    private final ProduitClient produitClient;

    public FactureService(FactureRepository factRepo, ProduitClient client) {
        this.factureRepository = factRepo;
        this.produitClient = client;
    }

    public List<Facture> listerFactures() {
        return factureRepository.findAll();
    }

    public Facture trouverFacture(Long id) {
        return factureRepository.findById(id)
                                .orElseThrow(() -> new FactureIntrouvableException(id));
    }

    public Facture creerFacture(List<LigneCommande> commande) {
        List<LigneFacture> lignes = commande.stream()
                                             .map(ligne -> {
                                                ProduitDto produit = produitClient.trouveProduit(ligne.produitId());
                                                return new LigneFacture(produit.id(), produit.nom(), produit.prix(), ligne.quantite());
                                             })
                                             .toList();
        return factureRepository.save(new Facture(lignes));
    }
    
}
