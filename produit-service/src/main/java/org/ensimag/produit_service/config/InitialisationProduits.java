package org.ensimag.produit_service.config;

import org.ensimag.produit_service.model.Produit;
import org.ensimag.produit_service.repository.ProduitRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component 
public class InitialisationProduits implements CommandLineRunner {

    private ProduitRepository produitRepository;

    public InitialisationProduits(ProduitRepository prodRepo) {
        this.produitRepository = prodRepo;
    }

    @Override
    public void run(String... args) {
        if (produitRepository.count() > 0) { return; }
        produitRepository.save(new Produit("Clavier", 10, 49.90));
        produitRepository.save(new Produit("Souris", 25, 19.90));
        produitRepository.save(new Produit("Ecran", 5, 199.90));
    }
    
}
