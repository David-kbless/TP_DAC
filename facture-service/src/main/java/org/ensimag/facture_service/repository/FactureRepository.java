package org.ensimag.facture_service.repository;

import org.ensimag.facture_service.model.Facture;
import org.springframework.data.jpa.repository.JpaRepository;

public interface FactureRepository extends JpaRepository<Facture, Long> {
    
}
