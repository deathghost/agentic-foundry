package com.agenticfoundry.architecture;

import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

import static com.tngtech.archunit.library.Architectures.layeredArchitecture;

@AnalyzeClasses(packages = "com.vid")
public class ArchitectureTest {

    @ArchTest
    static final ArchRule layeredArchitectureRule = layeredArchitecture()
        .consideringAllDependencies()
        .layer("Web").definedBy("..web..", "..controller..")
        .layer("Service").definedBy("..service..", "..application..")
        .layer("Domain").definedBy("..domain..")
        .layer("Persistence").definedBy("..persistence..", "..repository..")
        .whereLayer("Web").mayNotBeAccessedByAnyLayer()
        .whereLayer("Service").mayOnlyBeAccessedByLayers("Web")
        .whereLayer("Domain").mayOnlyBeAccessedByLayers("Web", "Service", "Persistence");
}
