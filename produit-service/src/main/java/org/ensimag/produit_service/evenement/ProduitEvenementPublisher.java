package org.ensimag.produit_service.evenement;

import org.ensimag.produit_service.model.Produit;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;

import org.slf4j.Logger;

@Component 
public class ProduitEvenementPublisher {
    public static final String TOPIC = "produits-evenements";

    private static final Logger log = LoggerFactory.getLogger(ProduitEvenementPublisher.class);

    private final KafkaTemplate<String, ProduitEvenement> kafkaTemplate;

    public ProduitEvenementPublisher(KafkaTemplate<String, ProduitEvenement> kafkaTemplate) {
        this.kafkaTemplate = kafkaTemplate;
    }

    public void publier(TypeEvenement type, Produit produit) {
        ProduitEvenement evenement = new ProduitEvenement(type, produit.getId(), produit.getNom(), produit.getQuantite(), produit.getPrix());
        
        kafkaTemplate.send(TOPIC, String.valueOf(produit.getId()), evenement);
        log.info("Evenement publié : {}", evenement);
    }
    
}
