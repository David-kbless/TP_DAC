package org.ensimag.facture_service.controller;

import java.net.URI;
import java.util.List;

import org.ensimag.facture_service.controller.FactureRequetes.NouvelleFacture;
import org.ensimag.facture_service.model.Facture;
import org.ensimag.facture_service.model.LigneFacture;
import org.ensimag.facture_service.service.FactureService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController 
@RequestMapping("/factures")
public class FactureController {

    private final FactureService factureService;

    @Value("${server.port}")
    private String port;

    public FactureController(FactureService factService) {
        this.factureService = factService;
    }

    @GetMapping
    public ResponseEntity<List<Facture>> listerFactures() {
        return ResponseEntity.ok()
                             .header("X-Instance-Port", port)
                             .body(factureService.listerFactures());
    }

    @GetMapping ("/{id}")
    public ResponseEntity<Facture> trouverFacture(@PathVariable Long id) {
        return ResponseEntity.ok()
                             .header("X-Instance-Port", port)
                             .body(factureService.trouverFacture(id));
    }

    @GetMapping("/{id}/nombre-produits")
    public ResponseEntity<Integer> nombreProduits(@PathVariable Long id) {
        return ResponseEntity.ok(factureService.trouverFacture(id).getNombreProduits());
    }

    @GetMapping("/{id}/total")
    public ResponseEntity<Double> prixTotal(@PathVariable Long id) {
        return ResponseEntity.ok(factureService.trouverFacture(id).getPrixTotal());
    }

    @GetMapping("/{id}/produit-plus-cher")
    public ResponseEntity<LigneFacture> produitLePlusCher(@PathVariable Long id) {
        return ResponseEntity.ok(factureService.trouverFacture(id).getProduitLePlusCher());
    }

    @PostMapping
    public ResponseEntity<Facture> creerFacture(@RequestBody NouvelleFacture requete) {
        if (requete.lignes() == null || requete.lignes().stream().anyMatch(l -> l.produitId() == null || l.quantite() <= 0)){
            return ResponseEntity.badRequest().build();
        }
        Facture cree = factureService.creerFacture(requete.lignes());
        return ResponseEntity.created(URI.create("/factures/" + cree.getId()))
                             .header("X-Instance-Port", port)
                             .body(cree);
    }
    
}
