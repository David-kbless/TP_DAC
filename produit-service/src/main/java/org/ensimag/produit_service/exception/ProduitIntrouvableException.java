package org.ensimag.produit_service.exception;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus (HttpStatus.NOT_FOUND)
public class ProduitIntrouvableException extends RuntimeException{

    public ProduitIntrouvableException(Long id) {
        super("Produit introuvable : " + id);
    }
    
}
