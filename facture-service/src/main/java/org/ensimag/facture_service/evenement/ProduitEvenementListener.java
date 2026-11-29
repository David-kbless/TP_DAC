package org.ensimag.facture_service.evenement;

import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

import org.slf4j.Logger;

@Component 
public class ProduitEvenementListener {
     private static final Logger log = LoggerFactory.getLogger(ProduitEvenementListener.class);

    private final CacheManager cacheManager;

    public ProduitEvenementListener(CacheManager cacheManager) {
        this.cacheManager = cacheManager;
    }

    @KafkaListener(topics = "produits-evenements", groupId = "facture-${server.port}")
    public void surEvenementProduit(ProduitEvenement evenement) {
        Cache cache = cacheManager.getCache("produits");
        if (cache != null) {
            cache.evict(evenement.produitId());
        }
        log.info("Evènement reçu {} pour le produit {} : entrée retirée du cache", evenement.type(), evenement.produitId());
    }
    
}
