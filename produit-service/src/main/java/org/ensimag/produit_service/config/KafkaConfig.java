package org.ensimag.produit_service.config;

import org.apache.kafka.clients.admin.NewTopic;
import org.ensimag.produit_service.evenement.ProduitEvenementPublisher;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.TopicBuilder;

@Configuration 
public class KafkaConfig {

    // Crée le topic au démarrage s'il n'existe pas encore
    @Bean
    public NewTopic topicProduits() {
        return TopicBuilder.name(ProduitEvenementPublisher.TOPIC)
                           .partitions(1)
                           .replicas(1)
                           .build();
    }
    
}
