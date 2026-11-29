package org.ensimag.produit_service.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.ensimag.produit_service.model.Produit;

public interface ProduitRepository extends JpaRepository<Produit, Long>{
    
}
