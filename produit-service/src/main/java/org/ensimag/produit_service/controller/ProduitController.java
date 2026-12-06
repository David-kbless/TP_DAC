package org.ensimag.produit_service.controller;

import java.net.URI;
import java.util.List;

import org.ensimag.produit_service.controller.ProduitRequetes.NouveauPrix;
import org.ensimag.produit_service.controller.ProduitRequetes.NouveauProduit;
import org.ensimag.produit_service.controller.ProduitRequetes.NouvelleQuantite;
import org.ensimag.produit_service.model.Produit;
import org.ensimag.produit_service.service.ProduitService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;


@RestController 
@RequestMapping ("/produits")
public class ProduitController {

    private final ProduitService produitService;

    @Value("${server.port}")
    private String port;

    public ProduitController(ProduitService produitService) {
        this.produitService = produitService;
    }

    // GET /produits
    @GetMapping
    public ResponseEntity<List<Produit>> listerProduits() {
        return ResponseEntity.ok()
                            .header("X-Instance-Port", port)
                            .body(produitService.listerProduits());
    }

    // GET /produits/{id}
    @GetMapping("/{id}")
    public ResponseEntity<Produit> trouverProduit(@PathVariable Long id) {
        return ResponseEntity.ok()
                            .header("X-Instance-Port", port)
                            .body(produitService.trouverProduit(id));
    }

    // POST /produits : ajout d'un produit
    @PostMapping
    public ResponseEntity<Produit> ajouterProduit(@RequestBody NouveauProduit requete) {
        if(requete.nom() == null || requete.quantite() < 0 || requete.prix() <= 0) {
            return ResponseEntity.badRequest().build();
        } 

        Produit cree = produitService.ajouteProduit(requete.nom(), requete.quantite(), requete.prix());
        return ResponseEntity.created(URI.create("/produits/" + cree.getId())).body(cree);
    }

    // PUT /produits/{id}/quantite : modification de la quantité disponible
    @PutMapping("/{id}/quantite")
    public ResponseEntity<Produit> modifierPrix(@PathVariable Long id, @RequestBody NouvelleQuantite requete) {
        if (requete.quantite() < 0) {
            return ResponseEntity.badRequest().build();
        }

        return ResponseEntity.ok(produitService.modifierQuantite(id, requete.quantite()));
    }

    // PUT /produits/{id}/prix : modification du prix
    @PutMapping("/{id}/prix")
    public ResponseEntity<Produit> modifierPrix(@PathVariable Long id, @RequestBody NouveauPrix requete) {
        if (requete.prix() <= 0) {
            return ResponseEntity.badRequest().build();
        }

        return ResponseEntity.ok(produitService.modifierPrix(id, requete.prix()));
    }

    // DELETE /produits/{id} : suppression d'un produit
    @DeleteMapping("/{id}")
    public ResponseEntity<Produit> supprimerProduit(@PathVariable Long id) {
        produitService.supprimerProduit(id);
        return ResponseEntity.noContent().build();
    }
    
}
