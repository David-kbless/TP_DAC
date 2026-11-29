package org.ensimag.applirep;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController 
public class HelloController {

    @Value("${server.port}")
    private String port;

    @GetMapping ("/hello")
    public String hello() {
        return "Hello World depuis le port " + port;
    }
    
}
