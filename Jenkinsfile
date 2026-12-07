// Declarative pipeline for cats-demo. Needs an agent with python3 (+ venv/pip) and Docker.
// The application is stdlib-only; requirements-dev.txt holds the CI tooling.
pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 15, unit: 'MINUTES')
        disableConcurrentBuilds(abortPrevious: true)
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        IMAGE = "cats-demo:${env.BUILD_NUMBER}"
        VENV = '.venv'
    }

    stages {
        stage('Checkout source code') {
            steps { checkout scm }
        }

        stage('Install Python dependencies') {
            steps {
                sh '''
                    python3 -m venv "$VENV"
                    "$VENV/bin/pip" install --quiet -r requirements-dev.txt
                '''
            }
        }

        stage('Code quality and linting') {
            steps {
                sh '''
                    python3 -m compileall -q cats tests
                    "$VENV/bin/ruff" check --isolated --select E9,F,B cats tests
                '''
            }
        }

        stage('Unit testing') {
            steps { sh 'python3 -m unittest -v tests.test_service' }
        }

        stage('API integration testing') {
            steps { sh 'python3 -m unittest -v tests.test_http' }
        }

        stage('Security scanning') {
            steps { sh '"$VENV/bin/bandit" -q -r cats' }
        }

        stage('Docker image build') {
            steps { sh 'docker build -t "$IMAGE" .' }
        }
    }

    post {
        failure {
            // Swap for slackSend / office365ConnectorSend if your Jenkins has the plugin configured.
            echo "Build ${env.BUILD_NUMBER} failed on ${env.BRANCH_NAME ?: 'n/a'}; see ${env.BUILD_URL}console"
        }
    }
}
