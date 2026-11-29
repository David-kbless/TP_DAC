package org.ensimag.produit_lb;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Load balancer dédié au service Produit.
 * Les clients n'appellent que ce point d'entrée ; il choisit une instance
 * de produit-service parmi celles enregistrées dans Eureka.
 */
@SpringBootApplication
public class ProduitLbApplication {

	public static void main(String[] args) {
		SpringApplication.run(ProduitLbApplication.class, args);
	}

}
