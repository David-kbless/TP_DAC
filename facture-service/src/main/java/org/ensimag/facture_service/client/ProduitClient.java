package org.ensimag.facture_service.client;

import org.ensimag.facture_service.exception.ProduitInconnuException;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.cloud.client.loadbalancer.LoadBalanced;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import org.slf4j.Logger;


@Component 
public class ProduitClient {
    
    private static final Logger log = LoggerFactory.getLogger(ProduitClient.class);

    private final RestClient restClient;

    public ProduitClient(@LoadBalanced RestClient.Builder builder,
                         @Value("${produit-service.url}") String produitServiceUrl)
    {
        this.restClient = builder.baseUrl(produitServiceUrl).build();
    }

    @Cacheable (cacheNames = "produits", key = "#id")
    public ProduitDto trouveProduit(Long id) {
        log.info("Cache non utilisé : un appel au service Produit pour le produit {}", id);
        return restClient.get()
                         .uri("/produits/{id}", id)
                         .retrieve()
                         .onStatus(status -> status.value() == HttpStatus.NOT_FOUND.value(),
                                    (requete, reponse) -> {throw new ProduitInconnuException(id); })
                         .body(ProduitDto.class);
    }
}
